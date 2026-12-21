# InsightIQ AI
### Your Intelligent Data & Research Platform

InsightIQ AI is a Python-based web platform that integrates data analysis, data cleaning, document intelligence, website investigation, SEO evaluation, and automated report generation into a unified dashboard.

The platform aims to simplify analytical and research tasks by providing users with a collection of practical tools through an accessible web interface.

---

## Key Features

### 1. Data Analysis
- Upload CSV and Excel datasets.
- Generate descriptive statistical summaries.
- Create interactive data visualizations.
- Detect statistical outliers using the Interquartile Range (IQR) method.
- Calculate Pearson correlations between numerical variables.
- Generate automatic analytical insights.
- Evaluate basic data quality indicators.

### 2. Data Cleaning
- Detect missing values.
- Handle missing data using multiple strategies.
- Identify and remove duplicate records.
- Export cleaned datasets to CSV and Excel formats.

### 3. PDF Intelligence
- Upload and process PDF documents.
- Extract text from PDF pages.
- Count document pages and words.
- Inspect extracted document content.

### 4. Website Analysis
- Analyze website titles and meta descriptions.
- Extract headings, links, images, and page text.
- Examine website content and structure.
- Identify frequently used words.

### 5. Website Comparison
- Compare two websites.
- Identify common and unique words.
- Compare basic content indicators.

### 6. Company Research
- Extract available company information from websites.
- Identify email addresses and phone numbers.
- Discover social media links.
- Locate relevant website pages, such as About and Contact pages.

### 7. SEO Analysis
- Evaluate basic SEO indicators.
- Inspect page titles and meta descriptions.
- Analyze headings and image alternative text.
- Check selected technical SEO elements.
- Generate an SEO score and recommendations.

### 8. Competitor Monitoring
- Save website content snapshots.
- Compare saved snapshots.
- Detect changes in titles, descriptions, headings, and page content.

### 9. AI Research
- Search for online information.
- Collect search results and text snippets.
- Generate basic extractive summaries.

### 10. AI Assistant
- Explain statistical and data analysis concepts.
- Answer questions about platform modules.
- Explain data cleaning techniques.
- Provide educational information about analytical methods.

### 11. Reports & Export
- Generate structured analytical reports.
- Export reports in PDF, JSON, and CSV formats.
- Store report history using SQLite.
- Retrieve and download previously generated reports.

---

## Technologies Used

| Category | Technologies |
|---|---|
| Programming Language | Python |
| Web Framework | Flask |
| Data Processing | Pandas, NumPy |
| Data Visualization | Plotly |
| Web Scraping | Requests, BeautifulSoup |
| PDF Processing | PyPDF |
| PDF Report Generation | ReportLab |
| Database | SQLite |
| Frontend | HTML, CSS, JavaScript |
| Excel Support | OpenPyXL, xlrd |

---

## Project Structure

```text
InsightIQ-AI/
├── app.py
├── config.py
├── requirements.txt
├── database/
├── modules/
│   ├── ai_assistant.py
│   ├── company_research.py
│   ├── comparison.py
│   ├── competitor_monitoring.py
│   ├── data_analyzer.py
│   ├── pdf_intelligence.py
│   ├── reports.py
│   ├── research.py
│   ├── seo_analyzer.py
│   └── website_analyzer.py
├── static/
│   ├── css/
│   ├── images/
│   └── js/
└── templates/
```

---

## Installation and Setup

### Prerequisites
- Python 3.10 or later.
- Git.

### 1. Clone the repository

```bash
git clone https://github.com/ayatibermacine25-rgb/InsightIQ-AI.git
cd InsightIQ-AI
```

### 2. Create a virtual environment

```bash
python3 -m venv venv
```

### 3. Activate the virtual environment

**Linux / macOS:**

```bash
source venv/bin/activate
```

**Windows:**

```bash
venv\Scripts\activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Run the application

```bash
python app.py
```

Open your browser and navigate to:

```text
http://127.0.0.1:5000
```

---

## Application Health Check

The platform provides a health-check endpoint:

```text
http://127.0.0.1:5000/health
```

It returns basic information about the application's operational status.

---

## Technical Notes and Limitations

- **AI Assistant:** Currently uses a local rule-based response system rather than an external Large Language Model (LLM) API.
- **AI Research:** Uses online search results and basic extractive summarization. Availability depends on the external search service.
- **Competitor Monitoring:** Compares saved website snapshots when requested; it does not perform continuous background monitoring.
- **Website Analysis:** Results depend on website accessibility and may be affected by external security restrictions.
- **PDF Intelligence:** Text extraction depends on the PDF document containing extractable text. Scanned image-only documents may require OCR.

---

## Project Purpose

InsightIQ AI was developed as an academic project to demonstrate the practical integration of:

- Data analysis and statistical methods.
- Data cleaning and preprocessing.
- Interactive data visualization.
- Web scraping and information extraction.
- Document processing.
- Search and research tools.
- Automated report generation.
- Web application development.

The project brings these capabilities together in one platform to provide a practical environment for data analysis and digital research.

---

## License

Developed for academic and educational purposes.
---

## Academic Project Report

The complete academic report of InsightIQ AI is available here:

📄 [Download InsightIQ AI - Academic Report (PDF)](docs/InsightIQ-AI-Report.pdf)
