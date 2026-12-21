
# MailMate AI — Email Writing Studio

### Write Smarter. Communicate Better.

An AI-powered desktop email writing and office productivity application designed to simplify professional communication through generative AI, multilingual assistance, voice interaction and reusable email templates.

## Project Overview

MailMate AI provides a centralised workspace for creating, reviewing and sharing professional emails.

The application combines Gemini-powered content generation, customisable writing preferences, voice dictation, text-to-speech and communication tools to reduce repetitive email drafting tasks.

It is designed for professionals, businesses, students and individuals who require clear, structured and effective written communication.

## Project Objectives

- Simplify professional email writing.
- Reduce repetitive communication tasks.
- Assist with email replies and follow-ups.
- Improve writing clarity and consistency.
- Support multilingual communication.
- Provide accessible voice-assisted writing.
- Enable reusable email templates.

## Problems Addressed

| Problem | Proposed Solution |
|---|---|
| Time-consuming email drafting | AI email generation |
| Difficulty writing professional emails | Tone and style customisation |
| Repetitive communication | Reusable email templates |
| Language barriers | Multilingual email generation |
| Lengthy email conversations | Context-aware reply assistance |
| Manual typing | Voice dictation |
| Difficulty reviewing written content | Text-to-speech assistance |
| Switching between applications | Email and WhatsApp sharing |

## Key Features

### 1. AI Email Writing Assistant

- Professional email generation.
- AI-assisted email replies.
- Follow-up email preparation.
- Business communication.
- Meeting request drafting.
- Outreach email preparation.
- Apology and clarification emails.
- Customisable email subject and body.

### 2. Intelligent Writing Customisation

- Seven email task options.
- Seven writing tone options.
- Four email length options.
- Five output languages.
- Previous email thread input.
- Context-based draft generation.
- Editable generated content.

### 3. Multilingual Communication

Supported output languages include:

- English
- Kannada
- Hindi
- Telugu
- Marathi

Voice recognition and playback availability depend on the installed speech engine and language support.

### 4. Voice Assistance

- Speech-to-text dictation.
- Multilingual voice input.
- Voice-assisted email preparation.
- Text-to-speech email reading.
- Online and local voice options.
- Audio playback controls.

### 5. Email Templates and Signatures

- Save reusable email templates.
- Reload previously saved templates.
- Maintain a personalised email signature.
- Copy generated email content.
- Open and save text-based drafts.
- Reuse common communication workflows.

### 6. Email and WhatsApp Sharing

- Prepare emails for individual recipients.
- To, CC and BCC recipient fields.
- Open the default email application.
- WhatsApp sharing workflows.
- Copy generated messages.
- Prepare communication for multiple recipients.

Final recipient selection, review and sending remain under user control.

## Target Audience

- Office employees and managers.
- Human resource professionals.
- Recruiters.
- Business owners.
- Sales and marketing teams.
- Customer support teams.
- Teachers and educational institutions.
- Students and job seekers.
- Freelancers and entrepreneurs.

## Practical Use Cases

| Department | Example |
|---|---|
| Human Resources | Interview invitations and employee communication |
| Administration | Meeting requests and internal announcements |
| Sales | Client introductions and follow-up emails |
| Customer Support | Customer replies and apologies |
| Education | Academic and institutional correspondence |
| Management | Project updates and team communication |
| Recruitment | Candidate communication and application emails |

## Application Architecture

```mermaid
flowchart TD
    A[User Email Brief] --> B[MailMate AI]
    B --> C[Writing Preferences]
    B --> D[Previous Email Context]
    B --> E[Voice Dictation]
    C --> F[Gemini AI Engine]
    D --> F
    E --> F
    F --> G[Generated Email Draft]
    G --> H[Review and Edit]
    H --> I[Save or Copy]
    H --> J[Voice Reading]
    H --> K[Email Client]
    H --> L[WhatsApp Sharing]
```

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application development |
| Tkinter and ttk | Desktop graphical interface |
| Gemini REST API | Generative AI email assistance |
| Requests | API communication |
| JSON | Local template and settings storage |
| Faster Whisper | Optional speech recognition |
| SoundDevice | Optional audio recording |
| SciPy | Optional audio processing |
| gTTS | Online text-to-speech |
| pyttsx3 | Local text-to-speech |
| Threading | Background processing |
| WhatsApp Web | Message sharing |

## System Requirements

- Windows or compatible desktop operating system.
- Python 3.9 or newer.
- 4 GB RAM suggested for basic usage.
- 8 GB RAM recommended for voice processing.
- Internet connection for online AI services.
- Valid Gemini API key.
- Microphone for voice dictation.
- Speakers or headphones for audio playback.
- Required Python dependencies.

Hardware recommendations are estimates and have not been benchmarked.

## Installation Guide

### Clone the repository

```bash
git clone https://github.com/ShrishailJyoti/mailmate-ai.git
```

### Open the project directory

```bash
cd mailmate-ai
```

### Install dependencies

If requirements.txt is available:

```bash
pip install -r requirements.txt
```

### Launch the application

Rename the main Python file to mailmate_ai.py if desired.

```bash
python mailmate_ai.py
```

Alternatively, run the original Python filename.

### Configure the application

1. Open MailMate AI.
2. Enter a valid Gemini API key.
3. Select a supported AI model.
4. Choose the email task.
5. Select the tone, length and language.
6. Enter the email brief.
7. Generate the email.
8. Review, edit and share the final draft.

## Project Advantages

- Centralised email writing workspace.
- Reduced repetitive drafting effort.
- Consistent professional communication.
- Multilingual writing assistance.
- Accessible voice-based interaction.
- Reusable templates and signatures.
- Convenient communication sharing.
- User-controlled email review and sending.

## Project Presentation

The accompanying PowerPoint presentation provides a visual overview of:

- Application dashboard.
- Project objectives.
- Problems addressed.
- Target audience.
- Email writing workflow.
- Practical office use cases.
- Voice and sharing features.
- Technical architecture.
- Business advantages.

## Security and Privacy

- Never publish Gemini API keys.
- Avoid submitting confidential emails without authorisation.
- Review generated content before sending.
- Verify recipient addresses.
- Protect locally saved email drafts.
- Follow organisational data privacy policies.
- Do not use the application for unsolicited bulk messaging.

## Current Limitations

- Online AI generation requires internet access.
- AI-generated emails require human review.
- Voice availability depends on installed dependencies.
- Email sharing relies on a compatible default email client.
- WhatsApp sharing requires user interaction.
- The application does not independently deliver bulk emails.
- Performance and productivity improvements require further testing.

## Future Enhancements

- Secure Gmail and Outlook integration.
- Inbox summarisation.
- Intelligent email categorisation.
- Automated follow-up reminders.
- Scheduled email workflows.
- Advanced business communication analytics.
- Cloud-based template synchronisation.
- Mobile application integration.
- Enhanced multilingual voice assistance.

## Developer

**Shrishail Jyoti**

Areas of Interest:

- Artificial Intelligence
- Python Development
- Machine Learning
- Natural Language Processing
- Data Analytics
- Intelligent Automation
- Business Productivity Tools

---

Developed as an AI-powered professional communication and office productivity project.
