"""Speak kiosk text using an available system speech engine."""

import base64
import shutil
import subprocess
import sys


class Speech:
    def __init__(self):
        self.process = None

    def stop(self):
        if self.process is not None and self.process.poll() is None:
            self.process.terminate()
        self.process = None

    def speak(self, text):
        self.stop()
        if sys.platform == "darwin":
            command = ["say", "--", text]
        elif sys.platform == "win32":
            encoded = base64.b64encode(text.encode("utf-8")).decode("ascii")
            script = ("Add-Type -AssemblyName System.Speech; "
                      "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                      f"$s.Speak([Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('{encoded}')))")
            command = ["powershell", "-NoProfile", "-NonInteractive", "-Command", script]
        else:
            engine = shutil.which("espeak-ng") or shutil.which("espeak")
            if not engine:
                raise OSError("No system speech engine is available.")
            command = [engine, "--", text]
        self.process = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return self.process
