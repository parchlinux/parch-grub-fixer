"""Application launcher and private privileged worker entry points."""

import argparse
import json
import os
import stat
import sys


def _worker_main(argv):
    from .actions import ACTION_BOTH, ACTION_REPAIR, ACTION_UPGRADE, run_workflow
    from .config import console
    from .system import detect_parch
    from .utils import check_root

    check_root()
    console.file = sys.stderr

    parser = argparse.ArgumentParser(add_help=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--worker-scan", action="store_true")
    group.add_argument("--worker-run", action="store_true")
    parser.add_argument("--device")
    parser.add_argument("--fstype")
    parser.add_argument("--action", choices=("repair", "upgrade", "both"))
    args = parser.parse_args(argv)

    if args.worker_scan:
        systems = detect_parch()
        print("@@PARCH_RESULT@@" + json.dumps(systems), flush=True)
        return 0

    if not args.device or not args.fstype or not args.action:
        parser.error("--worker-run requires --device, --fstype and --action")

    device = os.path.realpath(args.device)
    if not device.startswith("/dev/") or not stat.S_ISBLK(os.stat(device).st_mode):
        raise ValueError("The selected target is not a valid block device.")

    allowed_filesystems = {"ext2", "ext3", "ext4", "btrfs", "xfs", "f2fs"}
    if args.fstype not in allowed_filesystems:
        raise ValueError("Unsupported filesystem type.")

    action_map = {
        "upgrade": ACTION_UPGRADE,
        "repair": ACTION_REPAIR,
        "both": ACTION_BOTH,
    }
    return run_workflow(
        {"device": device, "fstype": args.fstype},
        action_map[args.action],
    )


def main():
    args = sys.argv[1:]

    if args and args[0] in ("--worker-scan", "--worker-run"):
        try:
            return _worker_main(args)
        except Exception as exc:
            print(f"Error: {exc}", file=sys.stderr, flush=True)
            return 1

    if "--cli" in args:
        sys.argv.remove("--cli")
        from .cli import main as cli_main
        return cli_main()

    from .gui import main as gui_main
    return gui_main()


if __name__ == "__main__":
    raise SystemExit(main())
