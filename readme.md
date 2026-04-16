# 🧠 AI RCA Engine --- Config-Driven Root Cause Analysis System

This project is a **standalone AI-powered Root Cause Analysis (RCA)
engine** that analyzes data pipelines by comparing Excel datasets with
database outputs, validating discrepancies, and generating intelligent
insights using LLMs.

------------------------------------------------------------------------

## 🛠️ What This System Does

-   🔍 Performs **multi-stage validation** across data pipelines\
-   📊 Compares **Excel workfiles vs PostgreSQL data**\
-   ⚙️ Applies validation checks:
    -   Count match\
    -   Value match\
    -   Tolerance-based validation\
-   🧠 Generates **AI-based RCA insights** (DeepInfra / Groq /
    fallback)\
-   🧩 Supports **multiple pipelines via YAML configs**

------------------------------------------------------------------------

## 🧱 Key Features

### ⚙️ Config-Driven Design

-   Each pipeline is defined using YAML\
-   Easily extendable to new workflows

### 🔄 Multi-Stage Validation

-   Validates different stages of data pipelines\
-   Detects mismatches across transformations

### 🗄️ Dual Data Sources

-   Excel-based validation\
-   PostgreSQL integration

### 🤖 AI-Powered RCA

-   LLM-based reasoning\
-   Fallback to deterministic output if APIs unavailable

### ⚡ Standalone System

-   No scheduler\
-   No email system\
-   Fully local and reproducible

------------------------------------------------------------------------

## 📂 Project Structure

ai-rca-engine/ │ ├── benchmarks/ │ ├── rca/ │ │ ├── evaluators/ │ │ │
├── tools/ │ │ │ └── rca_decision_engine.py │ │ └── docs/ │ │ │ └──
config/ │ ├── mror.yaml │ └── term_mibor.yaml │ ├── examples/ │ ├──
mror.xlsx │ └── term_mibor.xlsx │ ├── main.py ├── rca_routes.py ├──
requirements.txt └── README.md

------------------------------------------------------------------------

## 🚀 Setup & Run

### 1. Create Virtual Environment

    python -m venv venv
    venv\Scripts\activate

### 2. Install Dependencies

    pip install -r requirements.txt

### 3. Run Server

    uvicorn main:app --reload

------------------------------------------------------------------------

## 🔗 API Usage

### Run MROR Pipeline

    /rca/run/mror?date=2024-01-01

### Run TERM MIBOR Pipeline

    /rca/run/term_mibor?date=2024-01-01

Swagger UI:

    http://127.0.0.1:8000/docs

------------------------------------------------------------------------

## 🧠 How It Works

1.  Load pipeline configuration\
2.  Read Excel workfile\
3.  Fetch database data\
4.  Run validation checks\
5.  Detect discrepancies\
6.  Generate RCA insights using LLM

------------------------------------------------------------------------

## 🔌 LLM Integration

-   DeepInfra (Primary)\
-   Groq (Fallback)\
-   Mock response if API keys not provided

------------------------------------------------------------------------

## 🛢️ Database

Uses PostgreSQL for data validation.

------------------------------------------------------------------------

## 💡 Use Cases

-   Financial data validation\
-   ETL pipeline debugging\
-   Data quality monitoring\
-   Automated RCA systems

------------------------------------------------------------------------

## ⚠️ Notes

-   Uses **sample/generic schemas**\
-   No company-sensitive data included

------------------------------------------------------------------------

## 🚀 Future Improvements

-   UI dashboard\
-   Advanced validation rules\
-   Pipeline visualization\
-   Model fine-tuning for RCA
