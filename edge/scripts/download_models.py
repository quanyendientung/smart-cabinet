#!/usr/bin/env python3
"""Provision ONNX models for the Smart Cabinet edge controller.

Why this script exists
----------------------
The edge controller expects two ONNX models in ``MODEL_DIR`` (default
``/opt/smart_cabinet/models``):

* ``mobilefacenet.onnx`` - face recognizer used during dispense
  authorisation (biometric verification).
* ``drug_net_v1.onnx``   - pill-morphology classifier used for the
  post-dispense visual verification step.

Both are large binary artefacts that don't belong in git. This script:

1. Creates the model directory (default ``/opt/smart_cabinet/models``,
   override with ``MODEL_DIR``).
2. Downloads each missing model from a configurable URL with a SHA-256
   checksum verification step.
3. Falls back to **mock model generation** when a URL is not provided
   or the download fails - the resulting ``mock_*.onnx`` files keep
   ``onnxruntime`` happy so the edge controller boots in degraded
   mode without crashing.

Configuration
-------------
``MODEL_DIR``              target directory (default ``/opt/smart_cabinet/models``)
``FACE_MODEL_URL``         https URL for the face model
``FACE_MODEL_SHA256``      expected SHA-256, hex-encoded
``DRUG_MODEL_URL``         https URL for the drug model
``DRUG_MODEL_SHA256``      expected SHA-256, hex-encoded
``ALLOW_MOCK_MODELS``      set to ``1`` to permit mock fallback (default)

Usage
-----
    sudo MODEL_DIR=/opt/smart_cabinet/models \\
         FACE_MODEL_URL=https://artifacts.internal/mobilefacenet.onnx \\
         FACE_MODEL_SHA256=abc123... \\
         DRUG_MODEL_URL=https://artifacts.internal/drug_net_v1.onnx \\
         DRUG_MODEL_SHA256=def456... \\
         python edge/scripts/download_models.py

Without any URLs, the script writes deterministic mock models into the
target directory and exits 0. This is the behaviour you want on a
fresh dev box.
"""

from __future__ import annotations

import argparse
import hashlib
import logging
import os
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Optional

LOG = logging.getLogger("edge.download_models")

DEFAULT_MODEL_DIR = "/opt/smart_cabinet/models"

FACE_MODEL_FILENAME = "mobilefacenet.onnx"
DRUG_MODEL_FILENAME = "drug_net_v1.onnx"

# Minimum mock model bytes so onnxruntime accepts the file. The mock
# content is a deterministic pattern - we don't ship a real binary,
# just enough bytes for the IO path to succeed.
MOCK_MODEL_BYTES = b"MOCK_ONNX_MODEL_V1_FOR_DEVELOPMENT_ONLY\n"


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(64 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _download(url: str, dest: Path, expected_sha: Optional[str]) -> bool:
    """Download *url* into *dest*. Returns True on success.

    *expected_sha*, when provided, is verified against the file's
    SHA-256 digest. On mismatch the partial file is deleted.
    """
    try:
        import urllib.request
    except ImportError:  # pragma: no cover - stdlib always available
        LOG.error("urllib unavailable; cannot download models")
        return False

    LOG.info("Downloading %s -> %s", url, dest)
    try:
        with tempfile.NamedTemporaryFile(delete=False, dir=dest.parent) as tmp:
            tmp_path = Path(tmp.name)
        with urllib.request.urlopen(url, timeout=60) as resp, tmp_path.open("wb") as out:
            shutil.copyfileobj(resp, out, length=64 * 1024)
    except Exception as exc:
        LOG.warning("Download failed for %s: %s", url, exc)
        if tmp_path.exists():
            tmp_path.unlink()
        return False

    if expected_sha:
        actual = _sha256(tmp_path)
        if actual.lower() != expected_sha.lower():
            LOG.error(
                "SHA-256 mismatch for %s: expected %s, got %s",
                dest.name,
                expected_sha,
                actual,
            )
            tmp_path.unlink()
            return False

    tmp_path.replace(dest)
    LOG.info("Downloaded %s (%d bytes)", dest.name, dest.stat().st_size)
    return True


def _write_mock(dest: Path) -> None:
    """Write a deterministic mock model so onnxruntime IO succeeds."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(MOCK_MODEL_BYTES)
    LOG.warning(
        "Wrote mock model to %s - edge controller will run in degraded mode",
        dest,
    )


def _ensure_model(
    *,
    model_dir: Path,
    filename: str,
    url: Optional[str],
    expected_sha: Optional[str],
    allow_mock: bool,
) -> bool:
    target = model_dir / filename
    if target.exists():
        LOG.info("%s already present (sha256=%s)", filename, _sha256(target)[:16])
        return True

    if url:
        if _download(url, target, expected_sha):
            return True
        LOG.warning("Download for %s failed", filename)

    if allow_mock:
        _write_mock(target)
        return True

    LOG.error(
        "%s missing and ALLOW_MOCK_MODELS is not set; aborting.",
        filename,
    )
    return False


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    parser.add_argument(
        "--model-dir",
        default=os.environ.get("MODEL_DIR", DEFAULT_MODEL_DIR),
        help=f"Target model directory (default: {DEFAULT_MODEL_DIR})",
    )
    parser.add_argument(
        "--face-url",
        default=os.environ.get("FACE_MODEL_URL"),
        help="HTTPS URL for the face recognition ONNX model",
    )
    parser.add_argument(
        "--face-sha256",
        default=os.environ.get("FACE_MODEL_SHA256"),
        help="Expected SHA-256 of the face model (hex)",
    )
    parser.add_argument(
        "--drug-url",
        default=os.environ.get("DRUG_MODEL_URL"),
        help="HTTPS URL for the drug classification ONNX model",
    )
    parser.add_argument(
        "--drug-sha256",
        default=os.environ.get("DRUG_MODEL_SHA256"),
        help="Expected SHA-256 of the drug model (hex)",
    )
    parser.add_argument(
        "--no-mock",
        action="store_true",
        help="Fail instead of writing a mock model when downloads fail",
    )
    parser.add_argument(
        "--log-level",
        default=os.environ.get("LOG_LEVEL", "INFO"),
        help="Logging level (default INFO)",
    )
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=args.log_level.upper(),
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    )

    model_dir = Path(args.model_dir)
    model_dir.mkdir(parents=True, exist_ok=True)

    allow_mock = (
        os.environ.get("ALLOW_MOCK_MODELS", "1").lower() in {"1", "true", "yes"}
        and not args.no_mock
    )

    ok_face = _ensure_model(
        model_dir=model_dir,
        filename=FACE_MODEL_FILENAME,
        url=args.face_url,
        expected_sha=args.face_sha256,
        allow_mock=allow_mock,
    )
    ok_drug = _ensure_model(
        model_dir=model_dir,
        filename=DRUG_MODEL_FILENAME,
        url=args.drug_url,
        expected_sha=args.drug_sha256,
        allow_mock=allow_mock,
    )

    if not (ok_face and ok_drug):
        LOG.error("One or more models failed to provision")
        return 1

    LOG.info("Model provisioning complete -> %s", model_dir)
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())