"""GTK4/libadwaita frontend for Parch GRUB Fixer."""

from . import __version__
import os
import shutil
import subprocess
import sys
import threading
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, GLib, Gtk


APP_ID = "org.parchlinux.GrubFixer"
RESULT_PREFIX = "@@PARCH_RESULT@@"


class GrubFixerWindow(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app)
        self.set_title("Parch GRUB Fixer")
        self.set_default_size(900, 680)
        self.set_size_request(680, 520)

        self.systems = []
        self.busy = False
        self.allow_close = False
        self.connect("close-request", self.on_close_request)

        header = Adw.HeaderBar()
        title = Adw.WindowTitle(title="Parch GRUB Fixer", subtitle="System recovery and maintenance")
        header.set_title_widget(title)

        self.about_button = Gtk.Button.new_from_icon_name("info-symbolic")
        self.about_button.set_tooltip_text("About Parch GRUB Fixer")
        self.about_button.update_property(
            [Gtk.AccessibleProperty.LABEL],
            ["About Parch GRUB Fixer"],
        )
        self.about_button.connect("clicked", self.on_about_clicked)
        header.pack_start(self.about_button)

        self.scan_button = Gtk.Button(label="Scan for installations")
        self.scan_button.add_css_class("suggested-action")
        self.scan_button.connect("clicked", self.on_scan_clicked)
        header.pack_end(self.scan_button)

        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        page.set_margin_top(24)
        page.set_margin_bottom(24)
        page.set_margin_start(28)
        page.set_margin_end(28)

        intro = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
        heading = Gtk.Label(label="Parch Linux installations")
        heading.add_css_class("title-1")
        heading.set_xalign(0)
        description = Gtk.Label(
            label="Scan your disks, select an installation, and choose a maintenance task."
        )
        description.set_xalign(0)
        description.set_wrap(True)
        description.add_css_class("dim-label")
        intro.append(heading)
        intro.append(description)
        page.append(intro)

        self.status = Gtk.Label(label="No scan has been performed yet.")
        self.status.set_xalign(0)
        self.status.add_css_class("dim-label")
        page.append(self.status)

        systems_group = Adw.PreferencesGroup(title="Detected installations")
        self.system_list = Gtk.ListBox()
        self.system_list.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.system_list.add_css_class("boxed-list")
        systems_group.add(self.system_list)
        page.append(systems_group)

        action_group = Adw.PreferencesGroup(title="Operation")

        self.action_dropdown = Gtk.DropDown.new_from_strings([
            "Repair GRUB",
            "Upgrade system",
            "Repair GRUB and upgrade",
        ])

        action_row = Adw.ActionRow(title="Choose an operation")
        action_row.add_css_class("compact-action-row")
        action_row.add_suffix(self.action_dropdown)
        action_row.set_activatable_widget(self.action_dropdown)

        action_group.add(action_row)
        page.append(action_group)

        controls = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        controls.set_halign(Gtk.Align.END)
        self.run_button = Gtk.Button(label="Run operation")
        self.run_button.add_css_class("suggested-action")
        self.run_button.add_css_class("pill")
        self.run_button.set_sensitive(False)
        self.run_button.connect("clicked", self.on_run_clicked)
        controls.append(self.run_button)
        page.append(controls)

        log_group = Adw.PreferencesGroup(title="Activity")
        log_scroll = Gtk.ScrolledWindow()
        log_scroll.set_min_content_height(150)
        log_scroll.set_max_content_height(230)
        log_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)

        self.log_view = Gtk.TextView()
        self.log_view.set_editable(False)
        self.log_view.set_cursor_visible(False)
        self.log_view.set_monospace(True)
        self.log_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.log_view.add_css_class("card")
        self.log_buffer = self.log_view.get_buffer()
        log_scroll.set_child(self.log_view)
        log_group.add(log_scroll)
        page.append(log_group)

        self.spinner = Gtk.Spinner()
        self.spinner.set_halign(Gtk.Align.START)
        page.append(self.spinner)

        toolbar = Adw.ToolbarView()
        toolbar.add_top_bar(header)
        toolbar.set_content(page)

        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroller.set_child(toolbar)
        self.set_content(scroller)

    def on_about_clicked(self, _button):
        about = Adw.AboutWindow(
            transient_for=self,
            application_name="Parch GRUB Fixer",
            developer_name="Parch Linux",
            version=__version__,

            website="https://github.com/parchlinux/parch-grub-fixer",
            issue_url="https://github.com/parchlinux/parch-grub-fixer/issues",

            copyright="© 2026 Parch Linux",
            license_type=Gtk.License.GPL_3_0,

            release_notes_version=__version__,
            release_notes=(
                "<p>Welcome to Parch GRUB Fixer!</p>"
                "<p>Added GUI application.</p>"
            ),
        )

        about.present()

    def on_close_request(self, _window):
        if self.allow_close:
            return False

        if not self.busy:
            return False

        dialog = Adw.MessageDialog(
            transient_for=self,
            heading="Operation in progress",
            body=(
                "A system operation is currently running.\n\n"
                "Closing the application now may interrupt the operation "
                "or leave the system in an incomplete state, especially "
                "during a package upgrade.\n\n"
                "Are you sure you want to close the application?"
            ),
        )

        dialog.add_response("keep", "Keep running")
        dialog.add_response("close", "Close anyway")

        dialog.set_response_appearance(
            "close",
            Adw.ResponseAppearance.DESTRUCTIVE,
        )
        dialog.set_default_response("keep")
        dialog.set_close_response("keep")

        def on_response(_dialog, response):
            if response == "close":
                self.allow_close = True
                self.close()

        dialog.connect("response", on_response)
        dialog.present()

        return True

    def append_log(self, message):
        end = self.log_buffer.get_end_iter()
        self.log_buffer.insert(end, message.rstrip() + "\n")
        mark = self.log_buffer.create_mark(None, self.log_buffer.get_end_iter(), False)
        self.log_view.scroll_to_mark(mark, 0.0, False, 0.0, 1.0)

    def set_busy(self, busy, message=None):
        self.busy = busy
        self.scan_button.set_sensitive(not busy)
        self.run_button.set_sensitive(
            not busy and bool(self.systems) and self.system_list.get_selected_row() is not None
        )
        if busy:
            self.spinner.start()
        else:
            self.spinner.stop()
        if message:
            self.status.set_text(message)

    def on_scan_clicked(self, _button):
        if self.busy:
            return
        self._request_sudo_and_run(["--worker-scan"], "Scanning disks…", self._scan_finished)

    def on_run_clicked(self, _button):
        if self.busy:
            return
        selected = self.system_list.get_selected_row()
        if selected is None:
            self.status.set_text("Select a Parch installation first.")
            return

        system = self.systems[selected.get_index()]
        actions = ["repair", "upgrade", "both"]
        action = actions[self.action_dropdown.get_selected()]
        args = [
            "--worker-run",
            "--device", system["device"],
            "--fstype", system["fstype"],
            "--action", action,
        ]
        self._request_sudo_and_run(
            args,
            f"Running {action} on {system['device']}…",
            self._operation_finished,
        )

    def _request_sudo_and_run(self, worker_args, status, callback):
        if shutil.which("sudo") is None:
            self._show_error("sudo was not found. Install sudo to run privileged operations.")
            return

        dialog = Adw.MessageDialog(
            transient_for=self,
            heading="Administrator authentication",
            body="This task needs administrator privileges. Enter your sudo password to continue.",
        )
        password = Gtk.PasswordEntry()
        password.set_show_peek_icon(True)
        dialog.set_extra_child(password)
        dialog.add_response("cancel", "Cancel")
        dialog.add_response("continue", "Continue")
        dialog.set_response_appearance("continue", Adw.ResponseAppearance.SUGGESTED)
        dialog.set_default_response("continue")
        dialog.set_close_response("cancel")

        def on_response(_dialog, response):
            secret = password.get_text()
            dialog.destroy()
            if response != "continue":
                return
            if not secret:
                self._show_error("A password is required.")
                return
            self.set_busy(True, status)
            self.append_log(status)
            threading.Thread(
                target=self._run_privileged,
                args=(worker_args, secret, callback),
                daemon=True,
            ).start()

        dialog.connect("response", on_response)
        dialog.present()
        password.grab_focus()

    def _run_privileged(self, worker_args, password, callback):
        package_root = str(Path(__file__).resolve().parent.parent)
        command = [
            "sudo", "-S", "-p", "",
            "env", f"PYTHONPATH={package_root}",
            sys.executable, "-m", "parch_grub_fixer.launcher",
            *worker_args,
        ]
        env = os.environ.copy()
        try:
            process = subprocess.Popen(
                command,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                env=env,
            )
            assert process.stdin is not None
            process.stdin.write(password + "\n")
            process.stdin.flush()
            process.stdin.close()

            output_lines = []
            assert process.stdout is not None
            for line in process.stdout:
                if line.startswith(RESULT_PREFIX):
                    output_lines.append(line[len(RESULT_PREFIX):].strip())
                else:
                    GLib.idle_add(self.append_log, line.rstrip())
            return_code = process.wait()
            result = {"returncode": return_code, "result_lines": output_lines}
        except Exception as exc:
            result = {"returncode": 1, "error": str(exc), "result_lines": []}

        GLib.idle_add(callback, result)

    def _scan_finished(self, result):
        self.set_busy(False)
        if result["returncode"] != 0:
            self.status.set_text("Scan failed.")
            self._show_error(result.get("error") or "Could not scan disks. Check the activity log.")
            return

        try:
            payload = result["result_lines"][-1]
            import json
            systems = json.loads(payload)
            if not isinstance(systems, list):
                raise ValueError("Unexpected scan result")
        except Exception:
            self.status.set_text("Could not read scan results.")
            self._show_error("The privileged scan returned an invalid response.")
            return

        self.systems = systems
        child = self.system_list.get_first_child()
        while child is not None:
            next_child = child.get_next_sibling()
            self.system_list.remove(child)
            child = next_child

        for item in systems:
            row = Gtk.ListBoxRow()
            box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            box.set_margin_top(10)
            box.set_margin_bottom(10)
            box.set_margin_start(12)
            box.set_margin_end(12)

            device_label = Gtk.Label(label=item["device"])
            device_label.set_xalign(0)
            device_label.set_hexpand(True)
            device_label.add_css_class("heading")
            fs_label = Gtk.Label(label=item["fstype"])
            fs_label.add_css_class("dim-label")
            box.append(device_label)
            box.append(fs_label)
            row.set_child(box)
            self.system_list.append(row)

        if systems:
            self.system_list.select_row(self.system_list.get_row_at_index(0))
            self.status.set_text(f"Found {len(systems)} Parch installation(s).")
        else:
            self.status.set_text("No Parch Linux installations were found.")
        self.run_button.set_sensitive(bool(systems))
        self.append_log(f"Scan complete: {len(systems)} installation(s) found.")

    def _operation_finished(self, result):
        self.set_busy(False)
        if result["returncode"] == 0:
            self.status.set_text("Operation completed successfully.")
            self.append_log("Operation completed successfully.")
        else:
            self.status.set_text("Operation failed.")
            self._show_error(result.get("error") or "The operation failed. See the activity log.")

    def _show_error(self, message):
        dialog = Adw.MessageDialog(
            transient_for=self,
            heading="Parch GRUB Fixer",
            body=message,
        )
        dialog.add_response("ok", "OK")
        dialog.set_default_response("ok")
        dialog.present()


class GrubFixerApplication(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, flags=0)

    def do_activate(self):
        window = self.props.active_window
        if window is None:
            window = GrubFixerWindow(self)
        window.present()

        css = Gtk.CssProvider()
        css.load_from_data(b"""
        .compact-action-row {
            min-height: 48px;
        }

        .compact-action-row > box {
            padding-top: 4px;
            padding-bottom: 4px;
        }
        """)

        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(),
            css,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )


def main():
    app = GrubFixerApplication()
    return app.run(sys.argv)


if __name__ == "__main__":
    raise SystemExit(main())
