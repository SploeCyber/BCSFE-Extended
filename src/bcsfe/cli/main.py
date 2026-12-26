from __future__ import annotations

"""Main class for the CLI."""

import sys
import traceback
from typing import Any, NoReturn
from bcsfe.cli import (
    file_dialog,
    color,
    feature_handler,
    save_management,
    dialog_creator,
)
from bcsfe import core, __app_name__, __version__
import json


class Main:
    """Main class for the CLI."""

    def __init__(self):
        self.save_file = None
        self.exit = False
        self.save_path = None
        self.fh = None

    def main(self, input_path: str | None = None):
        self.print_start_text()
        temp = core.SaveFile.get_temp_path()
        if temp.exists():
            from pathlib import Path
            from uuid import uuid4
            recovery = Path(core.SaveFile.get_saves_path().path) / "recovery" / uuid4().hex
            recovery.parent.mkdir(exist_ok=True)
            Path(temp.path).rename(recovery)
            color.color_print_key("recovery_location", path=recovery)
            if input_path is None and dialog_creator.yes_no_key("recover_previous"):
                self.load_save_options(str(recovery))
        while not self.exit:
            stop = self.load_save_options(input_path)
            if stop:
                break

    def print_locale_version(self):
        updater = core.Updater()
        local_version = updater.get_local_version()

        color.color_print_key(
            "local_version",
            local_version=local_version,
        )

    @staticmethod
    def check_update():
        """Check for updates."""

        updater = core.Updater()
        has_pre_release = updater.has_enabled_pre_release()
        local_version = updater.get_local_version()
        latest_version = updater.get_latest_version(has_pre_release)

        if latest_version is None:
            color.color_print_key("update_check_fail")
            return

        color.color_print_key(
            "version_line",
            local_version=local_version,
            latest_version=latest_version,
        )

        if core.Updater.beta_version_check(latest_version, local_version):
            update = dialog_creator.yes_no_key(
                "update_available", latest_version=latest_version
            )
            if update is None:
                return

            if update:
                if updater.update(latest_version):
                    color.color_print_key("update_success")
                else:
                    color.color_print_key("update_fail")
                sys.exit()
        else:
            color.color_print_key("no_update_required", app_name=__app_name__)

    def print_start_text(self):
        config = core.core_data.config
        version = config.get_str(core.ConfigKey.GAME_DATA_VERSION)
        if version.lower() == "auto":
            version = core.localize("latest_patch_mode" if config.get_bool(
                core.ConfigKey.LATEST_GAME_DATA_PATCH) else "exact_patch_mode")
        color.color_print_key("welcome", version=__version__, mode=version,
                              theme=core.core_data.theme_manager.get_name())
        print()

    def load_save_options(self, input_path: str | None = None):
        """Load save options."""
        save_file, stop = save_management.SaveManagement.select_save(True, input_path)
        if save_file is None:
            return stop
        self.save_file = save_file

        color.color_print_key(
            "current_save",
            inquiry_code=save_file.inquiry_code[:4]
            + "***"
            + save_file.inquiry_code[-2:],
            gv=save_file.game_version,
            cc=save_file.cc,
        )

        self.feature_handler()
        return False

    def feature_handler(self):
        """Run the feature handler."""
        if self.save_file is None:
            return
        self.fh = feature_handler.FeatureHandler(self.save_file)
        self.fh.select_features_run()

    @staticmethod
    def save_save_dialog(save_file: core.SaveFile) -> core.Path | None:
        """Save save file dialog.

        Args:
            save_file (core.SaveFile): Save file to save.

        Returns:
            core.Path: Path to save file.
        """
        path = file_dialog.FileDialog().save_file(
            "save_save_dialog",
            initialdir=core.SaveFile.get_saves_path().to_str(),
            initialfile="SAVE_DATA",
        )
        if path is None:
            return None
        path = core.Path(path)
        path.parent().generate_dirs()
        save_file.save_path = path
        return path

    @staticmethod
    def save_json_dialog(json_data: dict[str, Any]) -> core.Path | None:
        """Save json file dialog.

        Args:
            json_data (dict): Json data to save.

        Returns:
            core.Path: Path to save file.
        """
        path = file_dialog.FileDialog().save_file(
            "save_json_dialog",
            initialfile="SAVE_DATA.json",
            initialdir=core.SaveFile.get_saves_path().to_str(),
        )
        if path is None:
            return None
        path = core.Path(path)
        path.parent().generate_dirs()
        core.JsonFile.from_object(json_data).to_data().to_file(path)
        return path

    @staticmethod
    def load_save_file() -> core.Path | None:
        """Load save file from file dialog.

        Returns:
            core.Path: Path to save file.
        """
        path = file_dialog.FileDialog().get_file(
            "select_save_file",
            initialdir=core.SaveFile.get_saves_path().to_str(),
            initialfile="SAVE_DATA",
            ignore_json=True,
        )
        if path is None:
            return None
        path = core.Path(path)
        return path

    @staticmethod
    def load_save_data_json() -> tuple[core.Path, core.CountryCode] | None:
        """Load save data from json file.

        Returns:
            core.Path: Path to save file.
        """
        path = file_dialog.FileDialog().get_file(
            "load_save_data_json",
            initialfile="SAVE_DATA.json",
            initialdir=core.SaveFile.get_saves_path().to_str(),
        )
        if path is None:
            return None
        path = core.Path(path)
        if not path.exists():
            return None
        try:
            json_data = core.JsonFile.from_data(path.read()).as_object()
        except (json.JSONDecodeError, UnicodeDecodeError):
            color.color_print_key("parse_json_fail")
            return None
        try:
            save_file = core.SaveFile.from_dict(json_data)
        except core.SaveError:
            color.color_print_key(
                "load_json_fail", error=core.core_data.logger.get_traceback()
            )
            return None
        path = Main.save_save_dialog(save_file)
        if path is None:
            return None
        save_file.to_file(path)
        return path, save_file.cc

    @staticmethod
    def exit_editor(
        save_file: core.SaveFile | None = None, check_temp: bool = True
    ) -> NoReturn:
        """Exit the editor."""
        save_file_temp = None
        if check_temp:
            temp_path = core.SaveFile.get_temp_path()
            if temp_path.exists():
                try:
                    save_file_temp = core.SaveFile(temp_path.read())
                except core.SaveError as e:
                    tb = traceback.format_exc()
                    color.color_print_key("save_temp_fail", error=str(e), traceback=tb)
                    Main.leave()

        if save_file is None:
            save_file = save_file_temp
        if save_file is None:
            if check_temp:
                color.color_print_key("save_temp_not_found")
            Main.leave()
        if save_file_temp is None:
            save_file_temp = save_file

        try:
            print()
            color.color_print_key("checking_for_changes")
            if save_file.save_path is None:
                same = False
            else:
                same = save_file.save_path.read() == save_file.to_data()
        except core.SaveError:
            same = False

        discard_temp = same
        if not same:
            color.color_print_key("changes_found")
            print()
            answer = color.color_input_key("save_before_exit").strip().lower()
            discard_temp = answer in {"n", "no"}
            if answer in {"y", "yes"}:
                save_management.SaveManagement.save_save(save_file)
                discard_temp = bool(save_file.save_path and save_file.save_path.exists()
                                    and save_file.save_path.read() == save_file.to_data())
        else:
            color.color_print_key("no_changes")

        if discard_temp and check_temp and save_file is not save_file_temp:
            from pathlib import Path
            Path(core.SaveFile.get_temp_path().path).unlink(missing_ok=True)
        Main.leave()

    @staticmethod
    def leave() -> NoReturn:
        """Leave the editor."""
        color.color_print_key("leave")
        sys.exit()
