# Indigo Ana-Digi watch face (OnePlus Watch 3)

This is an analog-digital watch face built in Google's Watch Face Format, version 2, for Wear OS 5. It uses a 466 × 466 canvas, the Watch 3's native resolution. The package contains no app code: the watch draws `res/raw/watchface.xml` itself, which is the most battery-efficient way to build a Wear OS face.

## What's on it

One ring runs around the dial in four arcs. Each arc fills to show its reading, with the number and an icon beside it.

| Position | Shows | The arc fills with | Source |
|---|---|---|---|
| 12, 6, 9 | Numerals | | built in |
| 3 o'clock | Day of the week, date and digital time | | built in |
| Top left | Battery % | charge, 0 to 100% | the watch's battery level |
| Top right | Steps today | progress toward your step goal | the watch's step count and goal |
| Bottom left | Temperature | where it sits between today's low and high | the watch's weather feed |
| Bottom right | Heart rate | 40 to 180 bpm | the watch's heart-rate complication |

To change settings, long-press the face, then tap **Customize**. You can change:
- **Glow color:** Teal (default), Turquoise, Aqua green or Periwinkle.
- **Seconds hand:** on by default. Turning it off is the biggest single battery saving.
- **Battery gauge, Steps gauge, Temperature gauge:** on by default. Turn one off to empty that corner, then tap the corner to put any complication there. It's drawn in the same style, and its arc fills if the complication sends a range or a goal.
- **Bottom right:** heart rate by default. Tap it to pick a different complication.

## Battery design

- **True-black dial:** unused OLED pixels stay off.
- **No continuous redraws:** the minute hand steps once a minute. The seconds hand ticks once a second with a 0.1-second settle rather than a smooth sweep, and it's never drawn in always-on mode.
- **Readings the watch already has:** battery, steps and temperature are values the watch tracks anyway, so showing them, and filling their arcs, doesn't switch on any sensor.
- **No live heart-rate sensor:** the face doesn't read the heart-rate sensor itself. It shows the reading from the watch's own heart-rate complication, which updates on the watch's schedule.
- **Small files:** the face is vector shapes plus three subset Jost fonts (about 24 KB each). The only images are the hands and four 26-pixel icons.
- **Always-on mode** shows outlined hands, 12 dim markers and the date. Everything else, including every gauge, is hidden.

**OnePlus caveat:** the Watch 3 only runs OnePlus's own watch faces on its low-power chip. Any third-party face, this one included, runs in Smart mode on the main chip, and the watch warns about that when you apply it. To get the most battery life with this face, turn always-on display off or turn the seconds hand off.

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

- **Temperature shows "--":** the watch isn't getting weather data. Turn off **Temperature gauge**, then tap the bottom-left corner and pick your weather app's complication.
- **Steps or battery show nothing or 0:** turn off that gauge in Customize, then tap its corner and pick the matching complication.
- **Heart rate is blank:** tap the bottom-right corner in Customize and pick your health app's heart-rate complication. Some providers ask for permission the first time.
- **Heart rate shows a number but its arc stays empty:** the complication sends text the face can't read as a number.
- **Two readings overlap in one corner:** a complication was added there while the built-in gauge was still on. Turn that gauge off, or set the corner's complication to Empty.
- **Text sits a pixel or two high or low:** adjust the vertical offsets in `tools/gen_face.py` and regenerate.

## Files

- `watchface/src/main/res/raw/watchface.xml`: the whole face (generated)
- `watchface/src/main/res/drawable/`: the hands and icons (white, tinted by the face), the black edges drawn under the hands, and the picker preview
- `watchface/src/main/res/font/`: Jost Light, Regular and Medium, subset to Latin (SIL Open Font License; see `licenses/`)
- `tools/gen_face.py`: generates the XML, hands, icons and preview from one set of measurements. To change the design, edit it and run `python3 tools/gen_face.py watchface/src/main/res out/`
- `tools/render_xml.py`: draws `watchface.xml` with sample data as a check on the generated markup. It is not the watch's renderer
- `tools/make_fonts.py`: made the subset fonts
- Build files and the Gradle wrapper come from Google's official Watch Face Format sample (Apache 2.0)
