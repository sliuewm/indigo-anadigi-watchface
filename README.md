# Indigo Ana-Digi watch face (OnePlus Watch 3)

This is an analog-digital watch face built in Google's Watch Face Format, version 2, for Wear OS 5. It uses a 466 × 466 canvas, the Watch 3's native resolution. The package contains no app code: the watch draws `res/raw/watchface.xml` itself, which is the most battery-efficient way to build a Wear OS face.

## What's on it

| Position | Shows | Source |
|---|---|---|
| 12, 6, 9 | Numerals | built in |
| 3 o'clock | Day, date and digital time | built in |
| Top left | Battery gauge | complication (default: watch battery) |
| Top right | Steps | complication (default: step count) |
| Bottom right | Heart rate | complication (default: heart rate) |
| Bottom left | Temperature, with the ring showing where it sits between today's low and high | built-in Wear OS weather |

To change settings, long-press the face, then tap **Customize**. You can change:
- **Glow color:** Teal (default), Turquoise, Aqua green or Periwinkle.
- **Seconds hand:** on by default. Turning it off is the biggest single battery saving.
- **Built-in temperature:** on by default. Turn it off if you'd rather put your own complication in the bottom-left gauge.
- **Each gauge:** tap it to choose a different complication.

A gauge ring fills only when the complication sends a range or a goal. Battery does. Step and heart-rate complications usually send just a number, so those rings show the empty track with the value inside. If your fitness app offers a step goal ("goal progress") complication, that ring will fill toward your goal.

## Battery design

- **True-black dial:** unused OLED pixels stay off.
- **No continuous redraws:** the minute hand steps once a minute. The seconds hand ticks once a second with a 0.1-second settle rather than a smooth sweep, and it's never drawn in always-on mode.
- **Small files:** the face is vector shapes plus three subset Jost fonts (about 24 KB each). The only images are the hands.
- **Always-on mode** shows outlined hands, 12 dim markers and the date. Everything else, including all complications, is hidden.
- **Temperature** comes from the system weather feed, so no extra app or sensor runs.

**OnePlus caveat:** the Watch 3's low-power chip only drives always-on and raise-to-wake for OnePlus's own watch faces. With any third-party face, the main chip does that work. To get the most battery life, turn always-on display off or turn the seconds hand off.

## Install from your phone (no computer)

Every pull request is built and checked on GitHub. When a reviewed change is merged into `main`, GitHub builds the face again and attaches **Indigo-AnaDigi.apk** and its SHA-256 fingerprint (`Indigo-AnaDigi.apk.sha256`) to the repository's **Latest build** release.

1. On your phone, open this repository on GitHub, then go to **Releases › Latest build** and download **Indigo-AnaDigi.apk**. Optionally, compare its SHA-256 with the one in the release notes.
2. On the watch, turn on developer options, **ADB debugging** and **Wireless debugging** (see step 2 below).
3. Install **Wear Installer 2** from the Play Store, enter the watch's IP address, pair it with the code from **Pair new device**, then pick the APK.
4. On the watch, long-press the face, tap **+ Add** and choose **Indigo Ana-Digi**. Afterwards, turn off Wireless debugging.

**About updates:** unless a signing key is stored as the repository secret `DEBUG_KEYSTORE_B64`, each build is signed with its own one-off key. A new build then can't install over the old one: uninstall the old face first, which resets its settings. Storing the key (from a computer: Settings › Secrets and variables › Actions) makes every build install as an update.

## Build and install from a computer

1. **Open the project:** install Android Studio and open this folder. The first sync downloads Gradle and the Android build tools.
2. **Turn on developer mode on the watch:** open the About screen in Settings and tap the build number 7 times. Then, in Developer options, turn on **ADB debugging** and **Wireless debugging**.
3. **Pair the watch:** in Wireless debugging, tap "Pair new device", then run `adb pair <ip>:<pair-port>` and enter the code. After that, run `adb connect <ip>:<port>`.
4. **Install:** in Android Studio, pick the `watchface` run configuration and your watch, then click Run. Or from a terminal:
   ```
   ./gradlew :watchface:assembleRelease
   adb install watchface/build/outputs/apk/release/watchface-release.apk
   ```
5. **Choose it:** long-press the current face, swipe to **+ Add**, and pick **Indigo Ana-Digi**.

Once it's installed, turn off Wireless debugging, because leaving it on drains the battery.

## If something looks off on the watch

- **The temperature gauge shows "--":** the watch isn't getting Wear OS weather data. Turn off **Built-in temperature**, then tap the bottom-left gauge and pick your weather app's complication.
- **Text sits a pixel or two high or low:** the format centers text in its box, but fonts differ slightly. Adjust the `y` value of that `PartText` in `watchface.xml`.
- **A gauge is empty:** tap it in Customize and pick a complication. Some providers ask for permission the first time.

## Files

- `watchface/src/main/res/raw/watchface.xml`: the whole face
- `watchface/src/main/res/drawable/`: the hand images (white, so they take on the glow color) and the picker preview
- `watchface/src/main/res/font/`: Jost Light, Regular and Medium, subset to Latin (SIL Open Font License; see `licenses/`)
- `tools/`: the scripts that generated the XML, hands, fonts and preview. To change geometry, edit `gen_watchface.py` and run `python3 tools/gen_watchface.py watchface/src/main/res/raw/watchface.xml`
- Build files and the Gradle wrapper come from Google's official Watch Face Format sample (Apache 2.0)
