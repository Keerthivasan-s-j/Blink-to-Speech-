# Blink-To-Speak: Comprehensive System Architecture

## Overview
AI-Powered Morse Code Communication System with Eye Gaze Tracking, Gesture Recognition, NLP Assistance, and Accessibility Features for individuals with limited motor control.

---

## 1. System Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                         INPUT LAYER                                  │
├──────────────────────────┬──────────────────────────────────────────┤
│   Camera Hardware         │   User Input (Mouse/Keyboard)           │
│   - Webcam @ 30fps        │   - For testing/alternative input       │
│   - Real-time capture     │   - Fallback mode                       │
└──────────────────────────┴──────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    VISION & GESTURE LAYER                            │
├──────────────────────────────────────────────────────────────────────┤
│  ┌──────────────────┐  ┌───────────────────┐  ┌──────────────────┐  │
│  │  morse_camera.py │  │   morse_cv.py     │  │   morse_gaze.py  │  │
│  │  ─────────────── │  │  ────────────────│  │  ───────────────  │  │
│  │ • Frame capture  │  │ • Face detection │  │ • Gaze tracking  │  │
│  │ • Stream mgmt    │  │ • Landmarks(68) │  │ • Auto-calibration│  │
│  │ • Error handling │  │ • Pupil position │  │ • SOS detection  │  │
│  └──────────────────┘  └───────────────────┘  └──────────────────┘  │
│                                                                       │
│  ┌──────────────────┐  ┌───────────────────────────────────────┐    │
│  │  morse_eyes.py   │  │  GESTURE DETECTION (ML-Ready)         │    │
│  │  ──────────────  │  │  ──────────────────────────────────    │    │
│  │ • Blink detection│  │  • Eye blink → DOT/DASH/SPACE/DELETE  │    │
│  │ • EAR threshold │  │  • Eye gaze → Navigation               │    │
│  │ • State machine  │  │  • SOS gesture → Emergency (3 rotations)│  │
│  │ • Morse accum.   │  │  • Blink-to-select suggestion         │    │
│  └──────────────────┘  └───────────────────────────────────────┘    │
└──────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│                 MORSE & TEXT PROCESSING LAYER                        │
├──────────────────────────────────────────────────────────────────────┤
│  ┌─────────────────────┐      ┌──────────────────────────────────┐  │
│  │ morse_converter.py  │      │    ERROR CORRECTION (NEW)        │  │
│  │ ─────────────────── │      │    ──────────────────────────    │  │
│  │ • Morse dictionary  │      │ • Fuzzy string matching          │  │
│  │ • Code→text convert │      │ • Levenshtein distance           │  │
│  │ • Support 35+ chars │      │ • ML-based spell check (future)  │  │
│  └─────────────────────┘      └──────────────────────────────────┘  │
│                                                                       │
│  ┌──────────────────────┐     ┌───────────────────────────────────┐ │
│  │ morse_suggestions.py │     │  SENTENCE COMPLETION (NEW)        │ │
│  │ ────────────────────│     │  ────────────────────────────────│ │
│  │ • Word frequency    │     │ • N-gram language model           │ │
│  │ • 100+ common words │     │ • Context-aware prediction        │ │
│  │ • Word pair context │     │ • Full sentence generation        │ │
│  │ • Smart ranking     │     │ • Medical/accessibility vocab    │ │
│  └──────────────────────┘     └───────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│                  FEATURE & ACTION LAYER                              │
├──────────────────────────────────────────────────────────────────────┤
│  ┌─────────────────┐  ┌──────────────┐  ┌────────────────────────┐ │
│  │   TTS Module    │  │   Logger     │  │  Analytics Engine      │ │
│  │   (NEW)         │  │  (logging)   │  │  (NEW)                 │ │
│  ├─────────────────┤  └──────────────┘  ├────────────────────────┤ │
│  │• pyttsx3        │                    │ • Character frequency  │ │
│  │• Rate control   │                    │ • Morse input freq     │ │
│  │• Voice select   │                    │ • Session timeline     │ │
│  │• Async speaking │                    │ • Gesture usage        │ │
│  └─────────────────┘                    │ • Typing speed stats   │ │
│                                         └────────────────────────┘ │
│  ┌──────────────────┐  ┌─────────────────────────────────────────┐ │
│  │  File Operations │  │    PERSISTENCE & BACKUP                 │ │
│  │  (NEW)           │  │    ──────────────────────────────────── │ │
│  ├──────────────────┤  │ • SQLite for analytics                  │ │
│  │• Copy to clip    │  │ • Text file export                      │ │
│  │• Download .txt   │  │ • Session history                       │ │
│  │• Export CSV      │  │ • User preferences (future)             │ │
│  └──────────────────┘  └─────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    FLASK WEB LAYER                                   │
├──────────────────────────────────────────────────────────────────────┤
│              morse_flask.py - REST API Endpoints                     │
│  ────────────────────────────────────────────────────────────────   │
│                                                                      │
│  GET  /                    - Serve main page                        │
│  GET  /video_feed          - Stream camera frames via MJPEG         │
│  GET  /motion_data         - SSE stream: eye position, blink, text  │
│  GET  /suggestions         - Real-time word suggestions             │
│  GET  /analytics           - Dashboard data (JSON)                  │
│  POST /delete_char         - Remove last character                  │
│  POST /add_space           - Insert space                           │
│  POST /convert_morse       - Morse → Text conversion                │
│  POST /complete_sentence   - (NEW) AI sentence completion           │
│  POST /copy_text           - (NEW) Copy to clipboard                │
│  POST /download_text       - (NEW) Download as .txt file            │
│  POST /speak_text          - (NEW) Text-to-Speech playback          │
│  POST /auto_correct        - (NEW) Error correction                 │
│  POST /set_hovered_suggestion - Track cursor for blink-to-select    │
│                                                                      │
│  Plus: State management, session tracking, error logging            │
└──────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    PRESENTATION LAYER                                │
├──────────────────────────────────────────────────────────────────────┤
│             HTML5 + CSS3 + JavaScript (Vanilla)                      │
│  ────────────────────────────────────────────────────────────────   │
│                                                                      │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │             MAIN INTERFACE (Left Panel)                     │   │
│  │  ─────────────────────────────────────────────────────────  │   │
│  │  • Video feed with eye gaze cursor overlay                  │   │
│  │  • Real-time face landmarks visualization                  │   │
│  │  • Emergency status indicator                              │   │
│  │  • Performance metrics (FPS, latency)                       │   │
│  │  • Toggle controls (Eye Gesture, SOS, etc.)                 │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                                                      │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │          CONTENT PANEL (Right Panel)                        │   │
│  │  ─────────────────────────────────────────────────────────  │   │
│  │  • Speech output: Generated text display                    │   │
│  │  • Morse state: Current code (dots/dashes)                 │   │
│  │  • Action buttons: [⌫ BACK] [␣ SPACE] [✓ ENTER]           │   │
│  │  • Suggestions grid: Top 8 word predictions                 │   │
│  │  • Session history: Previously sent messages                │   │
│  │  • Speech controls: [🔊 SPEAK] [⚙ SPEED] [👤 VOICE]        │   │
│  │  • NEW: Dashboard tab with analytics & charts              │   │
│  │  • NEW: Advanced tab for error correction & completion     │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                                                      │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │         DASHBOARD (NEW)                                     │   │
│  │  ─────────────────────────────────────────────────────────  │   │
│  │  • Character frequency chart (Bar chart)                    │   │
│  │  • Morse input frequency (Line chart)                       │   │
│  │  • Session timeline (Timeline visualization)                │   │
│  │  • Gesture usage statistics (Pie chart)                     │   │
│  │  • Typing speed trend (Line chart)                          │   │
│  │  • Heatmap of eye gaze regions (Heatmap)                   │   │
│  │  Libraries: Chart.js, D3.js, Plotly (optional)             │   │
│  └─────────────────────────────────────────────────────────────┘   │
└──────────────────────────────────────────────────────────────────────┘
```

---

## 2. Data Flow Diagrams

### A. Real-time Gesture → Text Pipeline

```
Camera Frame (30fps)
    │
    ▼
dlib Face Detection (68 landmarks)
    │
    ├─→ Gaze: Pupil position → Screen coordinate (auto-calibrated)
    │       └─→ Mouse cursor movement
    │
    ├─→ Blink: Eye Aspect Ratio (EAR) → Classify duration
    │       └─→ DOT (150-400ms)
    │       └─→ DASH (400-1000ms)
    │       └─→ SPACE (1-2s)
    │       └─→ DELETE (2s+)
    │
    └─→ SOS: Eye rotation (3 cycles) → Emergency alert
            └─→ Audio + Visual alarm
            └─→ Contact emergency services

Accumulated Morse Code (list: [DOT, DASH, DOT, ...])
    │
    ▼
morse_converter.py
    - Look up in morse_dict
    - Generate text character(s)
    │
    ▼
NLP Processing
    ├─→ Word suggestions (context-aware)
    ├─→ Sentence completion (n-gram model)
    └─→ Error correction (fuzzy matching)
    │
    ▼
Display to User + Analytics tracking
    │
    ▼
SSE Stream to Browser → Real-time UI update
```

### B. User Action → Flask → Response Flow

```
User Clicks Button / Hovers Suggestion
    │
    ▼
JavaScript AJAX POST
    │
    ├─→ /delete_char
    ├─→ /add_space
    ├─→ /convert_morse
    ├─→ /speak_text (NEW)
    ├─→ /complete_sentence (NEW)
    ├─→ /auto_correct (NEW)
    └─→ /download_text (NEW)
    │
    ▼
Flask Route Handler
    - Update application state
    - Call backend modules
    - Generate response JSON
    │
    ▼
JavaScript Response Handler
    - Update DOM
    - Play audio/TTS (if applicable)
    - Trigger SSE update for video feed
    │
    ▼
User sees immediate feedback
```

---

## 3. Module Specifications

### Core Modules (Existing)

| Module | Purpose | Key Classes/Functions |
|--------|---------|----------------------|
| `morse_camera.py` | Capture video frames | `capture_frame()`, fallback mode |
| `morse_cv.py` | OpenCV utilities | Face detection, landmark extraction |
| `morse_gaze.py` | Eye gaze tracking | `get_gaze_direction()`, auto-calibration |
| `morse_eyes.py` | Blink classification | `classify_blink()`, `process_blink()` |
| `morse_converter.py` | Morse→Text | `convertMorseToText()` |
| `morse_suggestions.py` | Word suggestions | `get_suggestions()`, `get_next_word_suggestions()` |
| `morse_flask.py` | Web server | REST endpoints, SSE streaming |
| `morse_log.py` | Logging | Structured logging |

### New Modules to Add

| Module | Purpose | Key Features |
|--------|---------|--------------|
| `morse_tts.py` | Text-to-Speech | pyttsx3 integration, rate/voice control |
| `morse_nlp.py` | Advanced NLP | Sentence completion (n-grams), error correction |
| `morse_analytics.py` | Data tracking | Statistics collection, persistence |
| `morse_models.py` | ML models | Placeholders for future ML models |
| `morse_clipboard.py` | Clipboard ops | Copy/paste, file export |

---

## 4. Feature Specifications

### 4.1 Copy & Download Features
**File:** `morse_clipboard.py` (NEW)
- **Copy to Clipboard:** Use `pyperclip` library
- **Download as .txt:** Flask endpoint returns file stream
- **Export as CSV:** Analytics data export

### 4.2 Text-to-Speech (TTS)
**File:** `morse_tts.py` (NEW)
- **Engine:** `pyttsx3` (cross-platform)
- **Rate Control:** 0.5x - 2.0x speed (default 1.0x)
- **Voice Selection:** Available system voices
- **Async Playback:** Non-blocking TTS in background thread

### 4.3 Sentence Completion
**File:** `morse_nlp.py` (NEW)
- **n-gram Model:** Bigram/Trigram based on common English phrases
- **Context Window:** Last 1-2 words
- **Confidence Scoring:** Only suggest if confidence > 0.6
- **Medical Vocabulary:** Pre-trained with healthcare terms

### 4.4 Error Correction
**File:** `morse_nlp.py` (NEW)
- **Algorithm:** Levenshtein distance (fuzzy matching)
- **Dictionary:** 10K+ common English words
- **ML Ready:** Placeholder for transformer-based models (future)

### 4.5 Analytics Dashboard
**File:** `morse_analytics.py` (NEW)
- **Storage:** SQLite database
- **Tracked Metrics:**
  - Character frequency (which letters used most)
  - Morse symbol frequency (dots vs dashes)
  - Session timeline (when used)
  - Gesture usage (which gestures triggered)
  - Typing speed (chars/min)
  - Accuracy rate
- **Visualization:** Chart.js + D3.js in HTML

### 4.6 Gesture Recognition (ML-Ready)
**File:** `morse_models.py` (NEW) - Placeholder structure for:
- SOS Gesture Classifier
- Eye Blink Morse Classifier
- Head Movement Gesture Classifier
- Can be extended with TensorFlow/PyTorch models

---

## 5. Database Schema (SQLite)

```sql
-- Session tracking
CREATE TABLE sessions (
    id INTEGER PRIMARY KEY,
    start_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    end_time TIMESTAMP,
    duration_minutes FLOAT,
    characters_typed INTEGER,
    gestures_used INTEGER
);

-- Character frequency
CREATE TABLE character_usage (
    id INTEGER PRIMARY KEY,
    session_id INTEGER,
    character CHAR(1),
    count INTEGER,
    FOREIGN KEY(session_id) REFERENCES sessions(id)
);

-- Gesture tracking
CREATE TABLE gesture_log (
    id INTEGER PRIMARY KEY,
    session_id INTEGER,
    gesture_type VARCHAR(20),  -- 'SOS', 'BLINK_DOT', 'BLINK_DASH', etc.
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    duration_ms INTEGER,
    confidence FLOAT,
    FOREIGN KEY(session_id) REFERENCES sessions(id)
);

-- Typing speed
CREATE TABLE typing_speed (
    id INTEGER PRIMARY KEY,
    session_id INTEGER,
    timestamp TIMESTAMP,
    chars_per_minute FLOAT,
    FOREIGN KEY(session_id) REFERENCES sessions(id)
);
```

---

## 6. API Endpoint Specifications

### Existing Endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/` | Serve index.html |
| GET | `/video_feed` | MJPEG video stream |
| GET | `/motion_data` | SSE stream (gaze, blink, text) |
| GET | `/suggestions` | Word suggestions JSON |
| POST | `/delete_char` | Remove last character |
| POST | `/add_space` | Insert space |
| POST | `/convert_morse` | Morse → Text |
| POST | `/set_hovered_suggestion/:id` | Track cursor |

### New Endpoints to Add

| Method | Endpoint | Purpose | Response |
|--------|----------|---------|----------|
| POST | `/speak_text` | TTS playback | `{status, message}` |
| POST | `/complete_sentence` | Sentence completion | `{completion, confidence}` |
| POST | `/auto_correct` | Error correction | `{corrected_text, changes}` |
| POST | `/copy_text` | Copy to clipboard | `{status}` |
| POST | `/download_text` | Download .txt | File stream |
| GET | `/analytics` | Dashboard data | JSON with stats |
| POST | `/update_tts_rate` | Change TTS speed | `{rate}` |
| POST | `/update_tts_voice` | Change voice | `{voice}` |

---

## 7. ML Model Architecture (Future)

### Recommended Models

1. **SOS Gesture Classification**
   - Input: Eye rotation angle sequence (time series)
   - Model: LSTM or 1D CNN
   - Classes: [SOS, Normal]
   - Accuracy target: 95%+

2. **Next Word Prediction**
   - Input: Sequence of words
   - Model: Transformer (BERT-like) or LSTM
   - Output: Top-K next words with probabilities
   - Training data: Medical + general English corpus

3. **Morse Error Correction**
   - Input: Noisy morse sequence
   - Model: Seq2Seq with attention or BERT
   - Output: Corrected character
   - Training: Generate errors by corrupting clean morse

4. **Speech Rate Adaptation**
   - Input: User's blink timing patterns
   - Model: Gaussian Mixture Model (GMM) or HMM
   - Output: Optimal thresholds for dot/dash detection

### Implementation Path
- **Phase 1:** Rule-based + fuzzy matching (DONE)
- **Phase 2:** n-gram models for completion (TODO)
- **Phase 3:** Pre-trained transformers for error correction (TODO)
- **Phase 4:** Custom LSTM for gesture recognition (TODO)

---

## 8. Technology Stack

### Backend
- **Framework:** Flask 2.3+
- **Vision:** OpenCV, dlib
- **NLP:** NLTK, TextBlob
- **TTS:** pyttsx3
- **Database:** SQLite3
- **ML (Future):** TensorFlow, PyTorch, Transformers

### Frontend
- **HTML5 / CSS3 / JavaScript (Vanilla)**
- **Visualization:** Chart.js, D3.js, Plotly
- **Real-time:** Server-Sent Events (SSE)

### Utilities
- **Clipboard:** pyperclip
- **Logging:** Python logging module
- **File ops:** Built-in shutil, os

---

## 9. File Organization

```
Blink-To-Speak/
├── morse_camera.py          # Camera capture
├── morse_cv.py              # Computer vision utilities
├── morse_gaze.py            # Gaze tracking & calibration
├── morse_eyes.py            # Blink detection & classification
├── morse_converter.py       # Morse ↔ Text conversion
├── morse_suggestions.py     # Word suggestions engine
├── morse_log.py             # Logging setup
│
├── morse_tts.py             # [NEW] Text-to-Speech
├── morse_nlp.py             # [NEW] NLP: completion, correction
├── morse_analytics.py       # [NEW] Analytics & tracking
├── morse_clipboard.py       # [NEW] Clipboard & file ops
├── morse_models.py          # [NEW] ML model placeholders
│
├── morse_flask.py           # Flask app & routes
│
├── templates/
│   └── index.html           # [UPDATE] Add new UI elements
├── static/
│   └── style.css            # [UPDATE] Dashboard & new styles
│
├── blink_to_speak.db        # [NEW] SQLite database
├── requirements.txt         # [UPDATE] New dependencies
├── ARCHITECTURE.md          # [NEW] This document
└── README.md                # Updated documentation
```

---

## 10. Implementation Roadmap

### Phase 1: Essential Features (Week 1)
- [ ] Copy to clipboard feature
- [ ] Text file download
- [ ] Text-to-Speech with speed control
- [ ] Update requirements.txt
- [ ] Add new Flask routes
- [ ] Update HTML/CSS UI

### Phase 2: NLP Enhancement (Week 2)
- [ ] Implement n-gram sentence completion
- [ ] Add fuzzy matching error correction
- [ ] Create morse_nlp.py module
- [ ] Add error correction API endpoint
- [ ] Dashboard UI components

### Phase 3: Analytics & Dashboard (Week 2-3)
- [ ] Create SQLite database schema
- [ ] Implement morse_analytics.py
- [ ] Add analytics tracking to morse_eyes.py
- [ ] Create dashboard HTML&  JavaScript
- [ ] Implement analytics API endpoint

### Phase 4: ML Infrastructure (Week 3-4)
- [ ] Create morse_models.py with model placeholders
- [ ] Document model architectures
- [ ] Set up training pipeline infrastructure
- [ ] Add model prediction endpoints

### Phase 5: Optimization & Deployment (Week 4+)
- [ ] Performance testing
- [ ] UI/UX refinement
- [ ] Accessibility audit
- [ ] Documentation completion
- [ ] Deployment setup (Docker, etc.)

---

## 11. UI Layout Redesign

### Main Page Layout
```
┌──────────────────────────────────┬─────────────────────────────────┐
│                                  │                                 │
│     VIDEO FEED + GAZE            │      CONTROL PANEL              │
│     (Video + Eye Cursor)          │  ─────────────────────────────  │
│                                  │                                 │
│     Left Panel (60%)              │  Title: Blink-To-Speak          │
│                                  │                                 │
│     • Real-time video             │  [🚨 SOS ALERT] (if active)    │
│     • Eye gaze cursor             │                                 │
│     • FPS counter                 │  SPEECH OUTPUT:                 │
│     • Toggle buttons              │  ┌─────────────────────────┐   │
│       - Eye Gesture Toggle        │  │ Generated text display  │   │
│       - SOS Toggle               │  │ ("Hello world")         │   │
│       - Motion Visible            │  └─────────────────────────┘   │
│       - Debug Mode                │                                │
│                                  │  CURRENT MORSE:                │
│     • Performance panel            │  ┌─────────────────────────┐   │
│       - Latency (ms)              │  │ ·-·-·· ─────────── ··┐  │   │
│       - Confidence (%)             │  │ (dots and dashes)   │  │   │
│                                  │  └─────────────────────┘   │
│                                  │                                │
│                                  │  [⌫ BACK] [␣ SPACE] [✓ ENTER]   │
│                                  │                                │
│                                  │  SUGGESTIONS:                  │
│                                  │  ┌─────────────────────────┐   │
│                                  │  │ [hello] [world] [how]   │   │
│                                  │  │ [are] [you] [today]     │   │
│                                  │  │ [the] [and]             │   │
│                                  │  └─────────────────────────┘   │
│                                  │                                │
│                                  │  VOICE CONTROLS:               │
│                                  │  [🔊 SPEAK] [⚙ SPEED] [👤 VOICE]│
│                                  │                                │
│                                  │ Speed: ---|●|--  1.0x          │
│                                  │                                │
│                                  │  TABS:                         │
│                                  │  [📝 Editor] [📊 Dashboard]    │
│                                  │  [🔧 Advanced]                 │
│                                  │                                │
└──────────────────────────────────┴─────────────────────────────────┘
```

### Dashboard Tab Layout
```
┌─────────────────────────────────────────────────────────────────────┐
│ 📊 DASHBOARD - Session Analytics & Statistics                      │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  Session Stats:  Characters: 247 │ Duration: 15:32 │ Speed: 16 cpm │
│                  ─────────────────────────────────────────────────   │
│                                                                     │
│  ┌──────────────────────────────┐  ┌──────────────────────────────┐ │
│  │ Character Frequency (Bar)    │  │ Morse Symbol Freq (Pie)      │ │
│  │                              │  │                              │ │
│  │  A ████████                  │  │  Dots: 60%                   │ │
│  │  E ██████████████            │  │  Dashes: 40%                │ │
│  │  T ████████████              │  │                              │ │
│  │  O ██████████                │  │  [Pie Chart Visual]          │ │
│  │  I ████████                  │  │                              │ │
│  │                _____________  │  │                              │ │
│  └──────────────────────────────┘  └──────────────────────────────┘ │
│                                                                     │
│  ┌──────────────────────────────┐  ┌──────────────────────────────┐ │
│  │ Typing Speed Trend (Line)    │  │ Gesture Usage (Bar)          │ │
│  │                              │  │                              │ │
│  │  cpm                          │  │  SOS: ███ 5                  │ │
│  │  20├     /\          /\       │  │  Blink-Dot: ██████████ 120  │ │
│  │  15├    /  \        /  \     │  │  Blink-Dash: ████████ 90    │ │
│  │  10├___/    \______/    \____│  │  Select: ████ 45             │ │
│  │     └─────────────────────────  │                              │ │
│  └──────────────────────────────┘  └──────────────────────────────┘ │
│                                                                     │
│  ┌──────────────────────────────────────────────────────────────┐ │
│  │ Session Timeline (Interactive)                               │ │
│  │                                                               │ │
│  │  09:30 ●─── Start [A] [E] [T] [O] [I]                      │ │
│  │  09:45 ●─── SOS Triggered                                  │ │
│  │  10:00 ●─── [Hello] sent                                   │ │
│  │  10:15 ●─── [How are you] sent                            │ │
│  │  10:30 ●─── Session ended                                 │ │
│  │                                                               │ │
│  └──────────────────────────────────────────────────────────────┘ │
│                                                                     │
│  [Export as CSV] [Export as PDF] [Share Session] [Clear Data]    │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### Advanced Tab Layout
```
┌─────────────────────────────────────────────────────────────────────┐
│ 🔧 ADVANCED FEATURES                                               │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  AUTO-CORRECTION:                                                  │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ Current text: "helo wrld"                                   │   │
│  │ Suggestions:  [hello world] [halo world] [help world]       │   │
│  │ [✓ Accept] [✗ Reject] [Edit Manually]                      │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                                                     │
│  SENTENCE COMPLETION:                                              │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ You typed: "How are"                                        │   │
│  │ Completions:                                                │   │
│  │   "How are you?" (confidence: 92%)                          │   │
│  │   "How are you doing?" (confidence: 87%)                   │   │
│  │   "How are things?" (confidence: 78%)                      │   │
│  │ [Auto-complete] [Dismiss]                                 │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                                                     │
│  TEXT OPERATIONS:                                                  │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ [📋 Copy] [💾 Download] [🔗 Share] [🗑️ Clear All]          │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                                                     │
│  SETTINGS & PREFERENCES:                                           │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │                                                             │   │
│  │ Gesture Settings:                                          │   │
│  │  ✓ Eye blink input enabled                                │   │
│  │  ✓ SOS gesture enabled                                    │   │
│  │  ☐ Head tilt gesture (not yet)                           │   │
│  │                                                             │   │
│  │ TTS Settings:                                              │   │
│  │  Voice: [English Female ▼]                                 │   │
│  │  Speed: Slow [―●―――――――] Fast                             │   │
│  │  Volume: Low [―――――●――――] High                            │   │
│  │                                                             │   │
│  │ Suggestion Settings:                                       │   │
│  │  Show suggestions: ✓                                       │   │
│  │  Number of suggestions: [8 ▼]                              │   │
│  │  Context-aware ranking: ✓                                 │   │
│  │                                                             │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 12. Configuration & Tuning Parameters

```python
# Vision & Gesture Detection
FRAME_RATE = 30  # fps
EAR_THRESHOLD = 0.15  # Eye Aspect Ratio for blink detection
EAR_CONSECUTIVE_FRAMES = 2  # Frames for blink confirmation

# Blink Classification (milliseconds)
DOT_DURATION_MIN = 150
DOT_DURATION_MAX = 400
DASH_DURATION_MIN = 400
DASH_DURATION_MAX = 1000
SPACE_DURATION_MIN = 1000
SPACE_DURATION_MAX = 2000
DELETE_DURATION_MIN = 2000

# Gaze Tracking & Calibration
GAZE_SMOOTHING = 0.2  # 0-1, higher = more lag reduction
GAZE_CALIBRATION_MARGIN = 20  # pixels

# NLP & Suggestions
SUGGESTION_COUNT = 8
COMPLETION_CONFIDENCE_THRESHOLD = 0.6
CORRECTION_SIMILARITY_THRESHOLD = 0.8

# TTS
TTS_RATE_MIN = 0.5
TTS_RATE_MAX = 2.0
TTS_RATE_DEFAULT = 1.0

# Analytics
ANALYTICS_UPDATE_INTERVAL = 5  # seconds
SESSION_TIMEOUT = 1800  # 30 mins
```

---

## 13. Testing Strategy

### Unit Tests
- Morse conversion accuracy (100% expected)
- Suggestion ranking correctness
- Gesture classification confidence scores
- TTS playback verification

### Integration Tests
- Full pipeline: Camera → Vision → Gesture → Morse → Text
- Flask endpoints response times
- Database write/read consistency
- UI update propagation via SSE

### Performance Tests
- Frame processing latency < 50ms
- Suggestion API response < 100ms
- TTS startup < 500ms
- Dashboard load < 2s

### User Acceptance Tests
- Gaze tracking accuracy across screen
- Blink detection false positive rate < 5%
- Suggestion relevance (user satisfaction > 80%)
- TTS speech quality (MOS > 4.0)

---

## 14. Accessibility Standards Compliance

- **WCAG 2.1 AA** conformance
- High contrast color schemes
- Keyboard navigation support (future)
- Screen reader compatibility
- Text alternatives for all images
- Sufficient touch target sizes (48px minimum)

---

## 15. Security Considerations

- No API keys in source code (use environment variables)
- Validate all user inputs
- HTTPS in production
- No sensitive data in logs
- Database encryption at rest (future)
- Rate limiting on API endpoints
- CSRF protection for form submissions

---

## 16. Performance Optimization Checklist

- [x] Early frame termination for tiny eye regions
- [x] Gaze smoothing to reduce jitter
- [x] Lazy loading for suggestions
- [x] SSE instead of polling for updates
- [ ] Redis caching for frequently accessed data
- [ ] CDN for static assets (future)
- [ ] Database query optimization & indexing
- [ ] GPU acceleration for vision (CUDA, future)

---

**End of Architecture Document**

Version: 1.0 | Last Updated: March 2026
