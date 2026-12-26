# Assuming lateralus_lang/cli.py handles the CLI arguments like --backends
import sys
import argparse

def parse_backends(backends_str):
    if not backends_str:
        return []
    return [b.strip() for b in backends_str.split(',') if b.strip()]

def main():
    parser = argparse.ArgumentParser(description="Lateralus Language CLI")
    parser.add_argument("--backends", type=str, default="", help="Comma-separated list of compilation backends")
    args = parser.parse_args()
    
    backends = parse_backends(args.backends)
    # Remaining CLI and compilation flow...
    return backends

if __name__ == "__main__":
    main()