#!/usr/bin/env python3
"""
TPM Device Provisioning Script

Securely provisions a Smart Cabinet edge device by sealing the device secret
into the TPM 2.0 hardware boundary.

WARNING: This script should only be run in a SECURE FACILITY during initial
device provisioning. The secret will be sealed to this specific device's TPM.

Usage:
    python -m scripts.provision_tpm <DEVICE_SECRET>

Example:
    python -m scripts.provision_tpm "my-super-secret-device-key-12345"

Security Notes:
    - The secret is sealed to the TPM's cryptographic boundary
    - The secret cannot be extracted from the TPM
    - The secret can only be unsealed on this exact hardware platform
    - PCR (Platform Configuration Registers) binding is recommended for
      production deployments to ensure platform integrity
"""

import argparse
import logging
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.hal import TpmKeyManager, TpmError

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("provision")


def provision_device(
    secret: str, 
    storage_dir: str = "/opt/smart_cabinet/tpm",
    pcr_binding: bool = False
) -> bool:
    """
    Provision the device with a sealed secret.
    
    Args:
        secret: Device secret to seal
        storage_dir: Directory for TPM context files
        pcr_binding: Enable PCR binding for platform integrity
        
    Returns:
        True if provisioning succeeded
    """
    logger.info("=" * 60)
    logger.info("Smart Cabinet Device TPM Provisioning")
    logger.info("=" * 60)
    
    # Validate secret
    if len(secret) < 16:
        logger.error("Secret must be at least 16 characters")
        return False
    
    # Warn about production use
    if pcr_binding:
        logger.info("PCR binding: ENABLED (recommended for production)")
    else:
        logger.warning("PCR binding: DISABLED (use --pcr-binding for production)")
    
    try:
        # Initialize TPM manager
        tpm = TpmKeyManager(storage_dir=storage_dir)
        
        # Check TPM presence
        logger.info("Checking TPM 2.0 presence...")
        if not tpm._check_tpm_presence():
            logger.error("TPM 2.0 not found or not accessible")
            logger.info("Ensure tpm2-tools and tpm2-abrmd are installed:")
            logger.info("  sudo apt-get install -y tpm2-tools tpm2-abrmd")
            return False
        logger.info("TPM 2.0 detected")
        
        # Check for existing provisioning
        if tpm.verify_provisioning():
            logger.warning("Device appears to be already provisioned")
            response = input("Overwrite existing provisioning? (yes/no): ")
            if response.lower() != "yes":
                logger.info("Provisioning cancelled")
                return False
            logger.info("Overwriting existing provisioning...")
        
        # Provision the secret
        logger.info("Sealing secret to TPM...")
        tpm.provision_secret(secret, pcr_policy=pcr_binding)
        
        # Verify provisioning
        if tpm.verify_provisioning():
            logger.info("=" * 60)
            logger.info("PROVISIONING SUCCESSFUL")
            logger.info("=" * 60)
            logger.info(f"Storage directory: {storage_dir}")
            logger.info("The device secret is now sealed to the TPM.")
            logger.info("")
            logger.info("IMPORTANT SECURITY NOTES:")
            logger.info("  - The secret CANNOT be extracted from the TPM")
            logger.info("  - The secret can only be unsealed on this hardware")
            if pcr_binding:
                logger.info("  - The secret is bound to the current platform state")
            logger.info("")
            logger.info("To start the edge controller:")
            logger.info("  python -m src.main")
            return True
        else:
            logger.error("Provisioning verification failed")
            return False
            
    except TpmError as e:
        logger.error(f"TPM provisioning failed: {e}")
        return False
    except KeyboardInterrupt:
        logger.info("\nProvisioning cancelled by user")
        return False
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        return False


def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Provision Smart Cabinet edge device with TPM 2.0",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  Provision with default settings:
    python -m scripts.provision_tpm "my-secret-key-12345"
  
  Provision with PCR binding (production):
    python -m scripts.provision_tpm "prod-secret-key" --pcr-binding
  
  Custom storage directory:
    python -m scripts.provision_tpm "secret" --storage /data/tpm

Security:
  This script seals the device secret into TPM 2.0 hardware.
  The secret cannot be extracted and can only be unsealed on this device.
        """
    )
    
    parser.add_argument(
        "secret",
        nargs="?",
        help="Device secret to seal (minimum 16 characters)"
    )
    
    parser.add_argument(
        "--storage",
        default="/opt/smart_cabinet/tpm",
        help="TPM storage directory (default: /opt/smart_cabinet/tpm)"
    )
    
    parser.add_argument(
        "--pcr-binding",
        action="store_true",
        help="Bind secret to platform PCRs (recommended for production)"
    )
    
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Only verify existing provisioning without provisioning"
    )
    
    args = parser.parse_args()
    
    # Handle verify-only mode
    if args.verify:
        tpm = TpmKeyManager(storage_dir=args.storage)
        if tpm.verify_provisioning():
            logger.info("Device IS provisioned")
            logger.info(f"Storage: {args.storage}")
            return 0
        else:
            logger.info("Device is NOT provisioned")
            return 1
    
    # Require secret argument
    if not args.secret:
        parser.print_help()
        print("\nError: secret argument is required")
        return 1
    
    success = provision_device(
        secret=args.secret,
        storage_dir=args.storage,
        pcr_binding=args.pcr_binding
    )
    
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
