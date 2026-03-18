# 🎯 AI Interviewer

AI-powered mock interview application that generates role-specific questions and evaluates answers using LLM-based scoring.

---

## 🚀 Features

- Generate tailored interview questions from a job description  
- Conduct a structured 7-question interview (behavioral + technical)  
- Evaluate answers using LLM-based scoring  
- Provide detailed feedback with strengths and areas for improvement  
- Optional breakdown with ideal answers and scoring logic  

---

## 🧠 Tech Stack

- Python 3.11  
- Streamlit  
- OpenAI API (LLM-based evaluation)  
- Prompt Engineering (structured JSON outputs)  

---

## 📁 Project Structure

```
├── app.py              # Entry point (Streamlit app)
├── ui.py               # UI components
├── interview.py        # Interview flow & state management
├── ai.py               # OpenAI API calls & evaluation logic
├── prompts.py          # Prompt definitions
├── llm_as_a_judge.py   # Optional: prompt evaluation tool
├── requirements.txt    # Dependencies
├── .env                # API key (not committed)
```

---

## ⚙️ Installation & Setup

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd ai-interviewer
```

### 2. Create virtual environment (Python 3.11)

```bash
python3.11 -m venv venv
source venv/bin/activate
```

### 3. Upgrade pip & install dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Add your OpenAI API key

Create a `.env` file in the project root:

```
OPENAI_API_KEY=your_api_key_here
```

### 5. Run the app

```bash
streamlit run app.py
```

---

## 🧪 LLM-as-Judge (Optional)

`llm_as_a_judge.py` is a standalone script used to compare prompt variants and evaluate output quality using an LLM.

Run it with:

```bash
python llm_as_a_judge.py
```

This is not required for the main app but demonstrates prompt evaluation techniques.

---

## ⚙️ Model Configuration

| Component   | Model        | Temperature |
|------------|-------------|------------|
| Interview   | gpt-4o-mini | 0.7        |
| Evaluation  | gpt-4o-mini | 0.3        |

---

## 📦 Requirements

```
streamlit==1.50.0
openai==2.26.0
python-dotenv==1.2.1
```

---

## 📌 Notes

- Designed as a portfolio project demonstrating:
  - LLM integration  
  - prompt engineering  
  - structured evaluation pipelines  
- Focus on deterministic interview flow and robust JSON parsing  

---

## 🏷️ Tags

`ai` `llm` `streamlit` `openai` `nlp` `prompt-engineering` `python`
