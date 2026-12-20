# Parch GRUB Fixer

Parch GRUB Fixer helps you detect existing Parch Linux installations from a live
Linux environment, repair their GRUB bootloader, or perform a full system
upgrade.

The application provides a GTK4/libadwaita graphical interface by default. A
terminal-based interface is also available.

## Features

- Detects Parch Linux installations by inspecting partition filesystems and
  their `/etc/os-release` files.
- Supports common filesystems, including ext4, Btrfs (with root subvolume
  detection), XFS, and others supported by the system.
- Provides a graphical interface for selecting a detected installation and
  choosing an action.
- **Fix GRUB:** reinstalls GRUB for UEFI or BIOS systems and regenerates
  `grub.cfg`.
- **Full system upgrade:** runs a full `pacman -Syu` upgrade inside the
  selected installation.
- **Upgrade + Fix GRUB:** performs both operations in one workflow.
- Mounts target filesystems temporarily and prepares the required chroot
  environment, including `/dev`, `/proc`, `/sys`, and DNS configuration.
- Requests elevated privileges only for tasks that require system-level access.

## Usage

### Graphical interface (default)

Start the application as your regular user:

```sh
parch-grub-fixer
```

The graphical interface is the default. Do not launch it with `sudo`; the
application requests elevated privileges when a privileged task is needed.

### Command-line interface

To explicitly start the terminal interface:

```sh
sudo parch-grub-fixer --cli
```

The CLI must be run as root because its system operations require elevated
privileges.

### Run from the source tree

After installing the required system dependencies, you can start the
application directly from the repository without installing the Python
package:

```sh
PYTHONPATH=src python3 -m parch_grub_fixer
```

Add `--cli` to the module command to use the CLI, and run that CLI command as
root.

## Requirements

- Linux (preferably a Parch Linux live environment).
- Python 3.9 or newer.
- GTK4, libadwaita, and PyGObject for the graphical interface.
- Rich for the terminal interface.
- `sudo` for privilege elevation from the graphical interface.
- System utilities: `util-linux` (`lsblk`, `findmnt`, `mount`), `grub`,
  and `pacman`.

The exact package names for GTK, libadwaita, and Python bindings depend on your
Linux distribution.

## Installation

### Install with pip

From the project directory, install the package in an environment where its
Python dependencies are available (for example, a virtual environment):

```sh
python -m pip install .
```

Then launch the graphical interface as your regular user:

```sh
parch-grub-fixer
```

### Build a pacman package

The repository includes a `PKGBUILD`:

```sh
makepkg -f
```

Install the package using your distribution's package-management workflow.
Once installed, launch it as a regular user:

```sh
parch-grub-fixer
```

## How detection works

The application inspects available partitions for a Parch Linux installation.
For an already-mounted partition, it reads `/etc/os-release` directly.
Otherwise, it temporarily mounts the partition read-only and checks the same
file. An installation is identified when its `ID` field is `parch`.

For Btrfs filesystems, common root subvolumes such as `@`, `/`, and `ROOT`
are checked explicitly.

## License

GPL-3.0-or-later. See [LICENSE](LICENSE).
