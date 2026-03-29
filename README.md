<div align="center">
  <img src="https://img.icons8.com/fluency/256/heart-health.png" width="120" alt="MediFlow logo">
  
  # 🏥 MediFlow AI
  **Intelligent Medical Form Filling and Patient Risk Assessment Framework**
  
  [![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=Streamlit&logoColor=white)](https://streamlit.io/)
  [![Groq](https://img.shields.io/badge/Groq-f55036?style=for-the-badge&logo=groq&logoColor=white)](https://groq.com/)
  [![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org/)
</div>

<br>

**MediFlow AI** is an advanced, multi-agent AI framework designed perfectly and beautifully to streamline clinical workflows. It autonomously parses patient medical data, intelligently populates standard clinical forms, and utilizes advanced LLM integrations to evaluate risk assessments. Features a modern, mobile-responsive layout for modern doctors on the go!

---

## 🌟 Key Features

- **🪄 1-Click Auto-Fill**: Automatically populated clinical datasets representing typical patient scenarios.
- **🛡️ AI Risk Evaluation**: Context-aware pipeline connecting directly to `llama-3.1-8b-instant` via the Groq API for lightning fast, multi-categorized risk analysis.
- **🎨 Modern Dark Mode UI**: Highly responsive, beautiful interface inspired by the best in clinical software.
- **📄 Native PDF Engine**: Generates professional, compliant prescriptions ready to print or securely email natively using `fpdf2`.
- **📱 Fully Mobile Compatible**: Flawless experience on both desktop and mobile devices.

---

## 🛠️ Tech Stack

- **Frontend & App Framework**: [Streamlit](https://streamlit.io/)
- **Large Language Model Inference**: [Groq API](https://groq.com/) (`llama-3.1-8b-instant`)
- **PDF Generation**: [fpdf2](https://pyfpdf.github.io/fpdf2/)
- **Data Extractor Layer**: PyPDF2 
- **Styling**: Native CSS injections (`Plus Jakarta Sans` & `Inter` fonts)

---

## 🚀 Local Installation

Get up and running locally in seconds.

```bash
# Clone the repository
git clone https://github.com/your-username/mediflow-ai.git
cd mediflow-ai

# Install the required dependencies
pip install -r requirements.txt

# Create an environment file with your Groq API Key
echo 'GROQ_API_KEY="your_api_key_here"' > .env

# Run the project natively
streamlit run app.py
```

---

## ☁️ Deployment (Render)

This project has been meticulously configured for **1-click deployments** via [Render.com](https://render.com). 

We've provided a `render.yaml` configuration file within the repository, meaning you only need to sync your repository under the Render Dashboard using the **Render Blueprint** feature:
1. Connect your Github Account to Render.
2. Select **New Blueprint Instance**.
3. Choose the `mediflow-ai` repository. 
4. Under the dashboard, securely inject your `GROQ_API_KEY` into the **Environment Variables** tab.
5. Your instance will automatically scale and spin up!

---

<p align="center">
  <i>Developed with ❤️ for Intelligent Health Care Systems.</i>
</p>
