# 🛡 OHH Guard — Drowsiness Detection System

A real-time drowsiness detection system designed for security guards monitoring CCTV cameras. The application runs in the background and alerts the guard with a **fullscreen red warning triangle** and an **alarm sound** if they start falling asleep.

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-4.x-green?logo=opencv)
![MediaPipe](https://img.shields.io/badge/MediaPipe-Face_Mesh-orange)
![Platform](https://img.shields.io/badge/Platform-Windows-lightgrey?logo=windows)

---

## ✨ Features

| Feature                   | Description                                                               |
| ------------------------- | ------------------------------------------------------------------------- |
| 👁 **Eye Tracking**       | Real-time eye contour detection using MediaPipe Face Mesh (468 landmarks) |
| 📊 **EAR Algorithm**      | Eye Aspect Ratio calculation to detect closed eyes accurately             |
| 🔴 **Fullscreen Alert**   | Flashing red triangle overlay appears on top of all windows               |
| 🔊 **Alarm Sound**        | Alternating 880Hz/660Hz beeps through system speaker                      |
| 🖥 **Background Mode**    | Auto-minimizes after start — guard watches cameras undisturbed            |
| ⚙ **Adjustable Settings** | Sensitivity and delay sliders for fine-tuning                             |
| 📷 **Camera Preview**     | Live feed with eye contours, jawline mesh, and status badges              |
| 🎨 **Dark UI**            | Premium dark-themed interface                                             |

---

## 🚀 Quick Start

### Prerequisites

- Python 3.10 or higher
- Webcam connected to the computer
- Windows OS

### Installation

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/OHH-Guard.git
cd OHH-Guard

# Install dependencies
pip install -r requirements.txt

# Run the application
python main.py
```

### First Run

On the first run, the app will automatically download the MediaPipe face landmark model (~4MB).

---

## 📖 How It Works

```
Camera Feed → Face Detection → Eye Landmark Extraction → EAR Calculation
                                                              ↓
                                              EAR < Threshold for N frames?
                                              ↓ YES                ↓ NO
                                     🔴 ALERT + ALARM        ✅ All Good
```

**Eye Aspect Ratio (EAR)** is calculated using 6 key landmarks per eye:

```
EAR = (|P2 - P6| + |P3 - P5|) / (2 × |P1 - P4|)
```

When eyes are open, EAR ≈ 0.25–0.35. When closed, EAR drops below 0.20. If EAR stays below the threshold for the configured delay, the alarm triggers.

---

## 🖥 User Interface

### Settings Window

- **Camera Selector** — choose from available webcams
- **Sensitivity Slider** — adjust the EAR threshold (0.12 – 0.35)
- **Delay Slider** — how long eyes must be closed before alert (0.5s – 5.0s)
- **EAR Bar** — real-time visualization of eye openness
- **Live Preview** — camera feed with eye tracking overlays

### Alert Overlay

When drowsiness is detected:

- 🔴 Flashing red triangle appears center-screen on top of everything
- 🔊 Alarm beeps play through system speaker
- 📺 Settings window auto-restores from taskbar

When the guard opens their eyes, everything clears instantly.

---

## 📁 Project Structure

```
OHH-Guard/
├── main.py            # Main application (GUI + background monitoring)
├── detector.py        # Drowsiness detection (MediaPipe + EAR)
├── alarm.py           # Alarm system (Windows winsound)
├── create_icon.py     # Icon generator script
├── icon.ico           # Application icon
├── requirements.txt   # Python dependencies
└── README.md          # This file
```

---

## 🔧 Building Standalone EXE

```bash
pip install pyinstaller

pyinstaller --onedir --windowed --icon=icon.ico --name="OHH Guard" \
  --add-data="icon.ico;." --add-data="face_landmarker.task;." \
  --collect-all=numpy --collect-all=cv2 main.py
```

The executable will be at: `dist/OHH Guard/OHH Guard.exe`

---

## ⚙ Configuration

| Parameter                   | Default | Range       | Description                |
| --------------------------- | ------- | ----------- | -------------------------- |
| Sensitivity (EAR Threshold) | 0.22    | 0.12 – 0.35 | Lower = more sensitive     |
| Alert Delay                 | 1.5s    | 0.5 – 5.0s  | Time before alarm triggers |

---

## 🛠 Tech Stack

- **[OpenCV](https://opencv.org/)** — Video capture and image processing
- **[MediaPipe](https://mediapipe.dev/)** — Face landmark detection (468 points)
- **[NumPy](https://numpy.org/)** — Distance calculations
- **[Pillow](https://pillow.readthedocs.io/)** — Image conversion for tkinter
- **[Tkinter](https://docs.python.org/3/library/tkinter.html)** — GUI framework
- **winsound** — Native Windows alarm beeps

---

## 📄 License

This project is open source and available under the [MIT License](LICENSE).

---

## 🤝 Contributing

Contributions are welcome! Feel free to submit issues and pull requests.

---

<p align="center">
  <b>OHH Guard</b> — Keeping guards alert, one blink at a time. 🛡👁
</p>
