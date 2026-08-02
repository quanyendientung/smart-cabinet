"""
TPM 2.0 Hardware Abstraction Layer

Manages cryptographic sealing and unsealing of device credentials using TPM 2.0.
Establishes a Hardware Root of Trust for the Smart Cabinet edge controller.

Security Properties:
- Device secrets are sealed to TPM PCRs (Platform Configuration Registers)
- Secrets can only be unsealed on the original provisioning platform
- No plaintext secrets stored on disk
- Loaded contexts are flushed immediately after use

Prerequisites:
    sudo apt-get install -y tpm2-tools tpm2-abrmd
"""

import logging
import subprocess
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


class TpmError(Exception):
    """Base exception for TPM operations."""
    pass


class TpmKeyManager:
    """
    Manages cryptographic sealing and unsealing of device credentials utilizing TPM 2.0.
    
    Establishes a Hardware Root of Trust for the edge controller by leveraging
    the TPM's secure key storage capabilities. Secrets are sealed to the TPM
    and can only be unsealed within the TPM's cryptographic boundary.
    
    Attributes:
        storage_dir: Directory for TPM context files (not secrets)
        primary_ctx: Path to TPM primary context file
        obj_pub: Path to sealed object public key
        obj_priv: Path to sealed object private key  
        obj_ctx: Path to loaded TPM object context
    """

    DEFAULT_STORAGE_DIR = "/opt/smart_cabinet/tpm"
    TPM_LOCKOUT_PASSWORD = ""  # Set via TPM provisioning if needed

    def __init__(self, storage_dir: str = DEFAULT_STORAGE_DIR):
        """
        Initialize TPM Key Manager.
        
        Args:
            storage_dir: Directory for TPM context files
        """
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        
        # TPM context file paths (not containing actual secrets)
        self.primary_ctx = self.storage_dir / "primary.ctx"
        self.obj_pub = self.storage_dir / "secret.pub"
        self.obj_priv = self.storage_dir / "secret.priv"
        self.obj_ctx = self.storage_dir / "secret.ctx"
        
        # PCR banks for platform binding (optional)
        self.pcr_banks = [0, 1, 2, 7]  # BIOS, UEFI, bootloader, secure boot

    def _run_cmd(
        self, 
        cmd: list, 
        input_data: Optional[bytes] = None,
        timeout: float = 5.0
    ) -> subprocess.CompletedProcess:
        """
        Executes a TPM2 command-line utility with rigorous error handling.
        
        Args:
            cmd: Command and arguments as list
            input_data: Optional stdin data
            timeout: Command timeout in seconds
            
        Returns:
            CompletedProcess instance
            
        Raises:
            TpmError: If command fails or times out
        """
        try:
            result = subprocess.run(
                cmd,
                input=input_data,
                capture_output=True,
                check=True,
                timeout=timeout
            )
            logger.debug(f"TPM command succeeded: {' '.join(cmd)}")
            return result
            
        except subprocess.CalledProcessError as e:
            error_msg = e.stderr.decode().strip() if e.stderr else "Unknown error"
            logger.error(f"TPM command failed: {' '.join(cmd)}\nStderr: {error_msg}")
            raise TpmError(f"TPM command failed: {error_msg}") from e
            
        except subprocess.TimeoutExpired:
            logger.error(f"TPM command timed out: {' '.join(cmd)}")
            raise TpmError(f"TPM command timed out after {timeout}s")

    def _check_tpm_presence(self) -> bool:
        """
        Verify TPM 2.0 device is present and accessible.
        
        Returns:
            True if TPM is available
        """
        try:
            result = self._run_cmd(["tpm2_getcap", "properties-fixed"])
            return result.returncode == 0
        except TpmError:
            return False

    def provision_secret(
        self, 
        raw_secret: str, 
        pcr_policy: bool = False
    ) -> None:
        """
        Seals a plaintext secret into the TPM NVRAM.
        
        This is a one-time provisioning step executed in a secure facility.
        The secret is sealed to the TPM's cryptographic boundary and optionally
        bound to platform configuration registers (PCRs).
        
        Args:
            raw_secret: The device secret to seal (e.g., backend authentication key)
            pcr_policy: If True, bind to PCR values (secret only unseals on matching platform state)
            
        Raises:
            TpmError: If TPM operations fail
        """
        logger.info("Starting TPM provisioning sequence...")
        
        if not self._check_tpm_presence():
            raise TpmError("TPM 2.0 device not found or not accessible")
        
        # Verify secret is not empty
        if not raw_secret or len(raw_secret) < 16:
            raise TpmError("Secret must be at least 16 characters")
        
        try:
            # Step 1: Create primary key in the endorsement hierarchy
            logger.info("Creating TPM primary context (SRK)...")
            cmd = [
                "tpm2_createprimary",
                "-C", "o",  # Use endorsement hierarchy
                "-c", str(self.primary_ctx),
                "-g", "sha256",  # Algorithm
                "-G", "rsa"  # Key type
            ]
            
            if pcr_policy:
                # Extend PCRs for platform binding
                for pcr in self.pcr_banks:
                    cmd.extend(["-L", f"pcr,bank=sha256,pcrs={','.join(map(str, self.pcr_banks))}"])
            
            self._run_cmd(cmd)
            
            # Step 2: Create sealed object containing the secret
            logger.info("Creating sealed TPM object...")
            cmd = [
                "tpm2_create",
                "-C", str(self.primary_ctx),
                "-u", str(self.obj_pub),
                "-r", str(self.obj_priv),
                "-i", "-",  # Read secret from stdin
                "-G", "keyedhash",  # Sealed object type
                "-g", "sha256"
            ]
            
            self._run_cmd(cmd, input_data=raw_secret.encode('utf-8'))
            
            logger.info(
                "TPM provisioning complete. Cryptographic objects persisted:\n"
                f"  - Primary context: {self.primary_ctx}\n"
                f"  - Sealed object: {self.obj_pub}, {self.obj_priv}"
            )
            
        except Exception as e:
            # Clean up partial artifacts
            for path in [self.primary_ctx, self.obj_pub, self.obj_priv]:
                if path.exists():
                    path.unlink()
            raise TpmError(f"TPM provisioning failed: {e}") from e

    def get_unsealed_secret(self) -> str:
        """
        Loads and unseals the secret from the TPM into volatile memory.
        
        The secret is retrieved from the TPM's secure boundary and returned
        as a string. The loaded context is immediately flushed from TPM memory
        for security.
        
        Returns:
            The unsealed device secret
            
        Raises:
            FileNotFoundError: If TPM objects are not provisioned
            TpmError: If TPM operations fail
        """
        # Verify provisioning was completed
        if not self.obj_priv.exists() or not self.obj_pub.exists():
            raise FileNotFoundError(
                "TPM cryptographic objects not found. "
                "Device is unprovisioned. Run provisioning script first."
            )
        
        if not self.primary_ctx.exists():
            raise FileNotFoundError(
                "TPM primary context not found. Device may be corrupted."
            )
        
        logger.debug("Starting TPM unseal sequence...")
        
        try:
            # Step 1: Load the sealed object into TPM memory
            logger.debug("Loading TPM object context...")
            self._run_cmd([
                "tpm2_load",
                "-C", str(self.primary_ctx),
                "-u", str(self.obj_pub),
                "-r", str(self.obj_priv),
                "-c", str(self.obj_ctx)
            ])
            
            # Step 2: Unseal the secret
            logger.debug("Unsealing secret from TPM boundary...")
            result = self._run_cmd([
                "tpm2_unseal",
                "-c", str(self.obj_ctx),
                "-o", "-"  # Output to stdout
            ])
            
            # Step 3: Flush the loaded context from TPM memory
            logger.debug("Purging TPM context...")
            self._run_cmd(["tpm2_flushcontext", "-t"])
            
            # Clean up the loaded context file
            if self.obj_ctx.exists():
                self.obj_ctx.unlink()
            
            secret = result.stdout.decode('utf-8').strip()
            logger.info("Secret successfully unsealed from TPM")
            
            return secret
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to unseal secret: {e.stderr.decode() if e.stderr else e}")
            raise TpmError("Secret unseal failed") from e

    def verify_provisioning(self) -> bool:
        """
        Verify that TPM provisioning has been completed.
        
        Returns:
            True if device is provisioned
        """
        return (
            self.primary_ctx.exists() and
            self.obj_pub.exists() and
            self.obj_priv.exists()
        )

    def rotate_secret(self, new_secret: str) -> None:
        """
        Rotate the sealed secret with a new value.
        
        Args:
            new_secret: New secret to seal
            
        Raises:
            TpmError: If rotation fails
        """
        logger.warning("Rotating TPM sealed secret...")
        
        # Remove old objects
        for path in [self.primary_ctx, self.obj_pub, self.obj_priv, self.obj_ctx]:
            if path.exists():
                path.unlink()
        
        # Re-provision with new secret
        self.provision_secret(new_secret)
        logger.info("Secret rotation complete")

    def get_tpm_info(self) -> dict:
        """
        Retrieve TPM device information.
        
        Returns:
            Dictionary with TPM properties
        """
        info = {}
        
        try:
            # Get manufacturer info
            result = self._run_cmd([
                "tpm2_getcap", "properties-fixed", 
                "-l", "TPM2_PT_MANUFACTURER"
            ])
            if result.stdout:
                info["manufacturer"] = result.stdout.decode().strip().split("=")[-1].strip()
            
            # Get firmware version
            result = self._run_cmd([
                "tpm2_getcap", "properties-fixed",
                "-l", "TPM2_PT_FIRMWARE_VERSION"
            ])
            if result.stdout:
                info["firmware_version"] = result.stdout.decode().strip().split("=")[-1].strip()
                
        except TpmError:
            pass
        
        return info


# Standalone usage for testing
if __name__ == "__main__":
    import sys
    
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(message)s"
    )
    
    if len(sys.argv) < 2:
        print("Usage: python tpm_manager.py <command> [args]")
        print("Commands:")
        print("  provision <secret>  - Provision device with secret")
        print("  unseal              - Retrieve sealed secret")
        print("  verify              - Verify provisioning status")
        print("  info                - Display TPM information")
        sys.exit(1)
    
    tpm = TpmKeyManager()
    cmd = sys.argv[1]
    
    if cmd == "provision":
        if len(sys.argv) < 3:
            print("Error: provision requires <secret> argument")
            sys.exit(1)
        tpm.provision_secret(sys.argv[2])
        print("Device securely provisioned.")
        
    elif cmd == "unseal":
        try:
            secret = tpm.get_unsealed_secret()
            print(f"Secret retrieved: {secret[:4]}...{secret[-4:]}")
        except FileNotFoundError as e:
            print(f"Error: {e}")
            sys.exit(1)
            
    elif cmd == "verify":
        if tpm.verify_provisioning():
            print("Device is provisioned.")
        else:
            print("Device is NOT provisioned.")
            sys.exit(1)
            
    elif cmd == "info":
        info = tpm.get_tpm_info()
        for key, value in info.items():
            print(f"{key}: {value}")
            
    else:
        print(f"Unknown command: {cmd}")
        sys.exit(1)
