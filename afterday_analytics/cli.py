import argparse
import sys
import os
import json
from afterday_analytics.core.format import AfterdayPackage, generate_rsa_keypair

def main():
    parser = argparse.ArgumentParser(
        description="Afterday Analytics Portable Report Tool & Companion Viewer CLI"
    )

    subparsers = parser.add_subparsers(dest="command", help="Available subcommands")

    # 1. Pack Command
    pack_parser = subparsers.add_parser("pack", help="Pack a dashboard project into a .afterday package")
    pack_parser.add_argument("--dashboard", required=True, help="Path to dashboard metadata JSON")
    pack_parser.add_argument("--dataset", action="append", required=True, help="Table name and CSV file path mapping (e.g. Orders:orders.csv)")
    pack_parser.add_argument("--output", required=True, help="Output .afterday package destination path")
    pack_parser.add_argument("--password", help="Optional password to encrypt the package using AESGCM")
    pack_parser.add_argument("--key", help="Optional RSA private key file (.pem) for digital signature")

    # 2. Unpack Command
    unpack_parser = subparsers.add_parser("unpack", help="Unpack and verify a .afterday package file")
    unpack_parser.add_argument("--package", required=True, help="Path to the .afterday package file")
    unpack_parser.add_argument("--output-dir", required=True, help="Directory to extract files into")
    unpack_parser.add_argument("--password", help="Password for decryption if encrypted")
    unpack_parser.add_argument("--pubkey", help="Optional RSA public key file (.pem) for digital signature verification")

    # 3. Sign Command
    sign_parser = subparsers.add_parser("sign", help="Generate an RSA digital signature or generate signature keypairs")
    sign_parser.add_argument("--generate-keys", action="store_true", help="Generate a new RSA signature keypair")
    sign_parser.add_argument("--priv-out", default="private_key.pem", help="Private key output filename")
    sign_parser.add_argument("--pub-out", default="public_key.pem", help="Public key output filename")

    # 4. Verify Command
    verify_parser = subparsers.add_parser("verify", help="Verify the digital signature of a .afterday package")
    verify_parser.add_argument("--package", required=True, help="Path to the .afterday package file")
    verify_parser.add_argument("--pubkey", required=True, help="RSA public key file (.pem)")

    # 5. Server Command
    server_parser = subparsers.add_parser("server", help="Launch the web-based Afterday Viewer")
    server_parser.add_argument("--port", type=int, default=5200, help="Port to run the server on")
    server_parser.add_argument("--debug", action="store_true", help="Start server in debug mode")

    # 6. Desktop Command (Full BI Desktop App Launcher)
    subparsers.add_parser("desktop", help="Launch the complete Afterday Analytics Business Analyst Desktop Suite")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(0)

    if args.command == "pack":
        # Load dashboard JSON
        try:
            with open(args.dashboard, "r") as f:
                dash_data = json.load(f)
        except Exception as e:
            print(f"Error loading dashboard metadata: {e}")
            sys.exit(1)

        # Parse datasets mapping
        datasets = {}
        for entry in args.dataset:
            if ":" not in entry:
                print(f"Error: Invalid dataset mapping '{entry}'. Use format: TableName:path/to/data.csv")
                sys.exit(1)
            t_name, csv_path = entry.split(":", 1)
            try:
                with open(csv_path, "r") as f:
                    datasets[t_name] = f.read()
            except Exception as e:
                print(f"Error loading CSV dataset '{csv_path}': {e}")
                sys.exit(1)

        # Load private key if provided
        priv_pem = None
        if args.key:
            try:
                with open(args.key, "rb") as f:
                    priv_pem = f.read()
            except Exception as e:
                print(f"Error loading RSA key: {e}")
                sys.exit(1)

        try:
            pkg_bytes = AfterdayPackage.create_package(
                dashboard_data=dash_data,
                datasets=datasets,
                password=args.password,
                private_key_pem=priv_pem
            )
            with open(args.output, "wb") as f:
                f.write(pkg_bytes)
            print(f"Successfully created portable report package: {args.output} ({len(pkg_bytes)} bytes)")
            if args.password:
                print("Encryption mode: AES-GCM password protected")
            if priv_pem:
                print("Digital Signature: RSA signature attached")
        except Exception as e:
            print(f"Failed to create package: {e}")
            sys.exit(1)

    elif args.command == "unpack":
        try:
            with open(args.package, "rb") as f:
                pkg_bytes = f.read()
        except Exception as e:
            print(f"Error reading package file: {e}")
            sys.exit(1)

        pub_pem = None
        if args.pubkey:
            try:
                with open(args.pubkey, "rb") as f:
                    pub_pem = f.read()
            except Exception as e:
                print(f"Error loading public key file: {e}")
                sys.exit(1)

        try:
            results = AfterdayPackage.read_package(
                pkg_bytes,
                password=args.password,
                public_key_pem=pub_pem
            )

            # Write extracted files to output dir
            os.makedirs(args.output_dir, exist_ok=True)

            with open(os.path.join(args.output_dir, "dashboard.json"), "w") as f:
                json.dump(results["dashboard"], f, indent=2)

            with open(os.path.join(args.output_dir, "metadata.json"), "w") as f:
                json.dump(results["metadata"], f, indent=2)

            os.makedirs(os.path.join(args.output_dir, "datasets"), exist_ok=True)
            for t_name, csv_content in results["datasets"].items():
                with open(os.path.join(args.output_dir, f"datasets/{t_name}.csv"), "w") as f:
                    f.write(csv_content)

            print(f"Successfully unpacked package into: {args.output_dir}")
            print(f"Digital Signature Verification status: {results['signature_status']}")
        except Exception as e:
            print(f"Failed to unpack package: {e}")
            sys.exit(1)

    elif args.command == "sign":
        if args.generate_keys:
            try:
                priv, pub = generate_rsa_keypair()
                with open(args.priv_out, "wb") as f:
                    f.write(priv)
                with open(args.pub_out, "wb") as f:
                    f.write(pub)
                print(f"Successfully generated 2048-bit RSA keypair!")
                print(f"  Private key: {args.priv_out}")
                print(f"  Public key:  {args.pub_out}")
            except Exception as e:
                print(f"Keypair generation failed: {e}")
                sys.exit(1)
        else:
            print("Please provide --generate-keys to generate new RSA keypairs.")

    elif args.command == "verify":
        try:
            with open(args.package, "rb") as f:
                pkg_bytes = f.read()
            with open(args.pubkey, "rb") as f:
                pub_pem = f.read()

            # Read package which performs the public key signature verification internally
            results = AfterdayPackage.read_package(pkg_bytes, public_key_pem=pub_pem)
            print(f"Success: Signature status is: {results['signature_status']}")
            print("Report Package is authentic and has not been tampered with.")
        except Exception as e:
            print(f"Verification Failed: {e}")
            sys.exit(1)

    elif args.command == "server":
        print(f"Starting Afterday Viewer Flask Server on port {args.port}...")
        from afterday_analytics.server import app
        app.run(port=args.port, debug=args.debug)

    elif args.command == "desktop":
        print("Launching Afterday Analytics Business Analyst Desktop Suite...")
        from afterday_analytics.desktop import main as run_desktop
        run_desktop()

if __name__ == "__main__":
    main()
