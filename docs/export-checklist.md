# Export checklist

What to copy off the unit so this repo can become a true record of what runs on site.

Drop every raw file into `inbox/` at the top of this repo. `inbox/` is git-ignored and raw exports are
never committed. Each file is scrubbed first: every key, password, token, IP address, MAC address and
network name becomes a `!secret` or is removed. Only the scrubbed copy goes into the repo.

Copy files whole and unedited. Do not tidy them or remove secrets by hand, because the point is to
compare the real thing with what the repo holds now.

## 1. Last-flashed ESPHome YAML

**Where it is.** Not on the ESP. A flashed board holds only the compiled firmware, so the YAML is on
whichever computer ran the last `esphome run`.

**How to find it.**

1. On the build computer, search for `ghck-esp.yaml` and for any other YAML whose `esphome:` `name:` is
   `esp32-p4-eth`. The file may be named after the device, not `ghck`. There may be more than one copy.
2. Beside the YAML that was built there is a `.esphome/` folder. Inside it, `build/esp32-p4-eth/` holds
   the last build made from that copy, including a `firmware.bin`. Note that file's modified time.
3. Find out when the running firmware was compiled. ESPHome prints it in the device's boot log, and Home
   Assistant shows it on the device's page next to the firmware version.
4. The YAML to export is the one whose last build time matches the running firmware's compile time.

**Drop in `inbox/`:** the YAML as `ghck-esp.yaml`. If you cannot tell which copy was flashed, drop every
candidate and say so in the notes file.

**Do not export `secrets.yaml`.** List the secret names the YAML uses in the notes file. The values stay
on the build computer.

**Will live at:** `esphome/ghck-esp.yaml`, replacing the current copy. Any new secret names are added to
`esphome/secrets.yaml.example` with placeholder values.

## 2. Home Assistant automations, including "Arcade Off"

**Where it is.** Automations made in the Home Assistant UI are all stored in one file, `automations.yaml`,
in Home Assistant's config folder (the folder that holds `configuration.yaml`). On DietPi the
documented location of that folder is `/mnt/dietpi_userdata/homeassistant`.

**How to find it.**

1. Copy `automations.yaml` whole. This is the best export because it holds every automation at once.
2. Open `configuration.yaml` and look at the `automation:` lines. If any automation is written there
   directly or pulled in from another file, copy those too.
3. If you cannot reach the files, export each automation by hand: Settings > Automations & scenes, open
   the automation, three-dot menu, Edit in YAML, copy all of it. Do this for every automation in the
   list, not only the three known ones ("Arcade On", "Arcade Off", "Arcade Button: Play Random Song &
   Auto-Stop"), and include disabled ones.

**Drop in `inbox/`:** `automations.yaml`, plus `configuration.yaml` (see item 3).

**Will live at:** `homeassistant/automations.yaml`, replacing the current copy.

## 3. `shell_command.set_mpd_volume`

**Where it is.** Shell commands can only be defined in YAML, never in the UI. Look for a
`shell_command:` block in `configuration.yaml`, or for a `shell_command: !include ...` line that names
another file.

**How to find it.**

1. Copy `configuration.yaml` whole, and any file its `shell_command:` line includes.
2. Read the `set_mpd_volume` line. If it runs a script file, copy that script too.

**Drop in `inbox/`:** `configuration.yaml`, the included file if there is one, and the script if there is
one.

**Will live at:** a new `homeassistant/shell_commands.yaml` holding only the
`shell_command:` block. A script, if there is one, goes beside it in `homeassistant/`. The rest of
`configuration.yaml` is used for checking and is not committed.

## 4. `mpd.conf`

**Where it is.** On the computer that runs MPD. The path depends on how MPD was installed, so check what
the running service loads instead of assuming.

**How to find it.**

1. `systemctl cat mpd` shows the service definition. If the start line names a config file, that is the
   one.
2. If it names none, MPD uses its default, which is usually `/etc/mpd.conf`.
3. `systemctl status mpd` confirms the service is the one that is running.

**Drop in `inbox/`:** the file as `mpd.conf`.

**Will live at:** a new `mpd/mpd.conf`. The repo has no place for MPD files yet,
so this adds one folder.

## 5. Notes file

Add `inbox/notes.txt` with:

- The date of the export.
- The ESPHome version and compile time of the running firmware (from step 1.3).
- Which YAML candidate you believe was flashed, and why.
- The secret names used by the ESPHome YAML.
- How `input_boolean.automation_active` was created: in the UI (Settings > Helpers) or in
  `configuration.yaml`.
- The make and model printed on the disco light and on the amplifier. Both are missing from
  [bill-of-materials.md](bill-of-materials.md).
- Anything on the unit that differs from this repo and that the files above would not show.

## When it is all in `inbox/`

Say so. The files are then scrubbed into the places listed above, and you see the diff against the
current repo files before anything is committed.

| Export | Drop in `inbox/` as | Lives in the repo at |
|---|---|---|
| Last-flashed ESPHome YAML | `ghck-esp.yaml` | `esphome/ghck-esp.yaml` |
| All Home Assistant automations | `automations.yaml` | `homeassistant/automations.yaml` |
| `shell_command.set_mpd_volume` | `configuration.yaml`, plus any include or script | `homeassistant/shell_commands.yaml` |
| MPD config | `mpd.conf` | `mpd/mpd.conf` |
| Notes | `notes.txt` | not committed |
