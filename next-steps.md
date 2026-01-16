# Next Steps & Feature Roadmap

This document outlines potential improvements and new features for the MIDI Metadata Analyzer, based on user feedback.

## High-Priority Features

### 1. Batch Processing
- **Goal:** Allow users to analyze an entire folder of MIDI files at once instead of one by one. This is the top-priority feature for improving workflow efficiency.
- **Implementation:**
    - Add a "Select Folder" button to the UI.
    - The application should iterate through all `.mid`/`.midi` files in the selected directory.
    - Display results in a list or table. Each row should represent a file and its status (e.g., "Pending", "Analyzed", "Error").
    - The user should be able to click on an analyzed file in the list to view its generated AI prompt.

### 2. Prompt Customization
- **Goal:** Give users more control over the generated AI prompt to tailor it to specific needs (e.g., music stocks).
- **Implementation:**
    - Add input fields to the UI, such as:
        - **Style/Mood:** A text field for the user to specify a desired style (e.g., "epic orchestral," "lo-fi chill"). This will be added to the prompt.
        - **Target Platform/Use Case:** A text field to define the context for the AI (e.g., "description for a production music library," "track summary for SoundCloud").
    - The content of these fields will be dynamically inserted into the final prompt sent to the AI.

## Experimental Features

### 3. Deeper Genre Analysis
- **Goal:** As an experimental feature, automatically predict the music genre to improve the accuracy of the generated metadata.
- **Implementation:**
    - Enhance the `analyzer.py` script.
    - Create a basic, rules-based engine that suggests a genre based on a combination of tempo, key, instrumentation, and rhythmic patterns.
    - Example rule: `(120-140 BPM) + (4/4 time) + (minor key) + (synth bass, drum machine) => Suggested Genre: "Electronic/Dance"`.
    - Add the predicted genre to the analysis data and the AI prompt as a strong hint.

## Prompt Engineering

### 4. AI Persona
- **Goal:** Improve the quality and relevance of the AI's output by setting a specific role for it.
- **Implementation:**
    - Prepend a "persona" instruction to the task section of the AI prompt.
    - **Example:** Modify the prompt to start with: `Please act as a professional music library curator and generate metadata for a MIDI music file based on the following analysis...`
