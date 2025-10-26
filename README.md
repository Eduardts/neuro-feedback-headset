# Closed-Loop Neuro-Feedback Headset

A closed-loop neurofeedback system using Muse 2 EEG headset with real-time alpha band analysis and haptic feedback.

## Project Structure

```
neuro-feedback-headset/
├── src/
│   ├── ble_client.py          # Python script to connect to Muse 2 via BLE
│   ├── dsp_filters.py         # Digital signal processing for alpha band analysis
│   └── feedback_logic.py      # Haptic feedback control logic
├── pwa/
│   ├── public/
│   │   └── index.html         # PWA entry point
│   ├── src/
│   │   ├── App.js             # React component for dashboard and visualization
│   │   └── service-worker.js
│   └── package.json
├── README.md
├── requirements.txt           # Python dependencies (bleak, scipy, numpy)
└── package.json               # Node.js dependencies for PWA
```

## Overview

Real-time EEG-based neurofeedback system with progressive web app interface for meditation and focus training.

## License

MIT License
