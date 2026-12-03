
import json
import re
import pandas as pd
import chromadb

from google import genai
from google.genai import types

from config import (
    GEMINI_API_KEY,
    CHAT_MODEL,
    EMBEDDING_MODEL,
    EXCEL_FILE,
    CHROMA_DIR,
    COLLECTION_NAME,
    TOP_K
)


# ------------------------------------------
# 1. INITIALIZE CLIENTS
# ------------------------------------------

client = genai.Client(
    api_key=GEMINI_API_KEY
)

chroma_client = chromadb.PersistentClient(
    path=str(CHROMA_DIR)
)

collection = chroma_client.get_collection(
    name=COLLECTION_NAME
)


# ------------------------------------------
# 2. LOAD EXCEL DATA INTO PANDAS
# ------------------------------------------

sheets = pd.read_excel(
    EXCEL_FILE,
    sheet_name=None
)

financial_df = sheets["Financial Analysis"].copy()

company_df = sheets["Company Summary"].copy()

year_df = sheets["Year-wise Summary"].copy()


# ------------------------------------------
# 3. AVAILABLE DATA DEFINITIONS
# ------------------------------------------

AVAILABLE_COMPANIES = [
    "Microsoft",
    "Tesla",
    "Apple"
]

AVAILABLE_YEARS = [2023, 2024, 2025]

AVAILABLE_METRICS = [
    "Total Revenue",
    "Net Income",
    "Total Assets",
    "Total Liabilities",
    "Operating Cash Flow",
    "Revenue Growth",
    "Net Income Growth",
    "Total Assets Growth",
    "Total Liabilities Growth",
    "Operating Cash Flow Growth",
    "Net Profit Margin",
    "Liabilities-to-Assets Ratio",
    "Operating Cash Flow Margin"
]


# ------------------------------------------
# 4. UNDERSTAND USER QUESTION
# ------------------------------------------

def create_query_plan(question, history):

    history_text = ""

    for message in history[-6:]:

        history_text += (
            f"{message['role']}: "
            f"{message['content']}\n"
        )

    prompt = f"""
You are a query understanding system for a financial
analysis chatbot.

The chatbot has data for:
Companies: Microsoft, Tesla, Apple
Fiscal years: 2023, 2024, 2025

Available metrics:
{AVAILABLE_METRICS}

Previous conversation:
{history_text}

Current user question:
{question}

Identify the user's intent and extract the relevant
companies, fiscal years and financial metrics.

Return ONLY valid JSON in this exact structure:

{{
    "intent": "lookup",
    "companies": [],
    "years": [],
    "metrics": [],
    "needs_comparison": false
}}

Intent must be one of:
lookup, compare, trend, rank, average, explain, general

Rules:
- Resolve follow-up questions using conversation history.
- Use exact company names.
- Years must be integers.
- Metrics must match the available metric names.
- If the question concerns all companies, leave companies empty.
- If no specific year is mentioned, leave years empty.
- Do not invent companies, years or metrics.
- Return empty arrays if information is not specified.
"""

    response = client.models.generate_content(
        model=CHAT_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.1,
            max_output_tokens=500
        )
    )

    try:

        plan = json.loads(response.text)

    except (json.JSONDecodeError, TypeError):

        match = re.search(
            r"\{.*\}",
            response.text or "",
            re.DOTALL
        )

        if not match:
            raise ValueError(
                "Gemini could not interpret the question."
            )

        plan = json.loads(match.group())

    # Validate extracted values.
    plan["companies"] = [
        company
        for company in plan.get("companies", [])
        if company in AVAILABLE_COMPANIES
    ]

    plan["years"] = [
        int(year)
        for year in plan.get("years", [])
        if int(year) in AVAILABLE_YEARS
    ]

    plan["metrics"] = [
        metric
        for metric in plan.get("metrics", [])
        if metric in AVAILABLE_METRICS
    ]

    return plan


# ------------------------------------------
# 5. GENERATE QUERY EMBEDDING
# ------------------------------------------

def embed_question(question):

    response = client.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=question
    )

    return response.embeddings[0].values


# ------------------------------------------
# 6. VECTOR DATABASE RETRIEVAL
# ------------------------------------------

def retrieve_vector_documents(question):

    query_embedding = embed_question(question)

    result = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(TOP_K, collection.count()),
        include=[
            "documents",
            "metadatas",
            "distances"
        ]
    )

    retrieved_documents = []

    for document, metadata in zip(
        result["documents"][0],
        result["metadatas"][0]
    ):

        retrieved_documents.append({
            "content": document,
            "metadata": metadata
        })

    return retrieved_documents


# ------------------------------------------
# 7. STRUCTURED PANDAS RETRIEVAL
# ------------------------------------------


def calculate_financial_insights(plan, financial_data):

    metric_columns = {
        "Total Revenue": "Total Revenue (USD Millions)",
        "Net Income": "Net Income (USD Millions)",
        "Total Assets": "Total Assets (USD Millions)",
        "Total Liabilities": "Total Liabilities (USD Millions)",
        "Operating Cash Flow": "Operating Cash Flow (USD Millions)",
        "Revenue Growth": "Revenue Growth (%)",
        "Net Income Growth": "Net Income Growth (%)",
        "Total Assets Growth": "Total Assets Growth (%)",
        "Total Liabilities Growth": "Total Liabilities Growth (%)",
        "Operating Cash Flow Growth": "Operating Cash Flow Growth (%)",
        "Net Profit Margin": "Net Profit Margin (%)",
        "Liabilities-to-Assets Ratio": "Liabilities-to-Assets Ratio (%)",
        "Operating Cash Flow Margin": "Operating Cash Flow Margin (%)"
    }

    metrics = plan.get("metrics", [])
    intent = plan.get("intent", "general")

    columns = [
        metric_columns[m]
        for m in metrics
        if m in metric_columns
        and metric_columns[m] in financial_data.columns
    ]

    if not columns:
        return "No specific numerical calculation requested."

    data = financial_data.copy()

    if intent == "rank":

        # If no year is specified, use the latest year.
        if not plan.get("years") and not data.empty:

            latest_year = data["Fiscal Year"].max()

            data = data[
                data["Fiscal Year"] == latest_year
            ]

        metric = columns[0]

        data = data.sort_values(
            by=metric,
            ascending=False
        )

        return (
            f"PANDAS RANKING RESULTS:\n"
            f"Ranking metric: {metric}\n"
            f"{data[['Company', 'Fiscal Year', metric]].to_string(index=False)}"
        )

    elif intent == "average":

        result = data.groupby("Company")[columns].mean()

        return (
            "PANDAS AVERAGE CALCULATIONS:\n"
            + result.to_string()
        )

    elif intent == "trend":

        result = data[
            ["Company", "Fiscal Year"] + columns
        ].sort_values(
            ["Company", "Fiscal Year"]
        )

        return (
            "PANDAS FINANCIAL TREND RESULTS:\n"
            + result.to_string(index=False)
        )

    elif intent == "compare":

        result = data[
            ["Company", "Fiscal Year"] + columns
        ]

        return (
            "PANDAS COMPARISON RESULTS:\n"
            + result.to_string(index=False)
        )

    return "Pandas financial records retrieved successfully."

def retrieve_structured_data(plan):

    companies = plan.get("companies", [])
    years = plan.get("years", [])

    # Financial Analysis sheet
    financial_data = financial_df.copy()

    if companies:
        financial_data = financial_data[
            financial_data["Company"].isin(companies)
        ]

    if years:
        financial_data = financial_data[
            financial_data["Fiscal Year"].isin(years)
        ]

    # Company Summary sheet
    company_data = company_df.copy()

    if companies:
        company_data = company_data[
            company_data["Company"].isin(companies)
        ]

    # Year-wise Summary sheet
    year_data = year_df.copy()

    if years:
        year_data = year_data[
            year_data["Fiscal Year"].isin(years)
        ]

    context = []

    context.append(
        "FINANCIAL ANALYSIS RECORDS:\n"
        + financial_data.to_string(index=False)
    )

    context.append(
        "\nCOMPANY SUMMARY:\n"
        + company_data.to_string(index=False)
    )

    context.append(
        "\nYEAR-WISE SUMMARY:\n"
        + year_data.to_string(index=False)
    )
    insights = calculate_financial_insights(
    plan,
    financial_data
)

    context.append(
        "\nPANDAS CALCULATED INSIGHTS:\n" + insights
    )
    
    return "\n".join(context)


# ------------------------------------------
# 8. GENERATE FINAL ANSWER
# ------------------------------------------

def generate_answer(
    question,
    plan,
    structured_context,
    vector_documents,
    history
):

    vector_context = ""

    for index, item in enumerate(vector_documents, 1):

        vector_context += (
            f"\nDocument {index}\n"
            f"Source: {item['metadata']['sheet']}\n"
            f"{item['content']}\n"
        )

    conversation_history = ""

    for message in history[-6:]:

        conversation_history += (
            f"{message['role']}: "
            f"{message['content']}\n"
        )

    prompt = f"""
You are a financial data analysis assistant.

Answer the user's question using the supplied data.

USER QUESTION:
{question}

QUERY PLAN:
{json.dumps(plan)}

STRUCTURED FINANCIAL DATA:
{structured_context}

VECTOR RETRIEVED CONTEXT:
{vector_context}

PREVIOUS CONVERSATION:
{conversation_history}

INSTRUCTIONS:

1. Base financial figures strictly on the supplied data.
2. Never invent financial numbers.
3. Preserve the fiscal year and company context.
4. All financial figures are in USD millions unless
   explicitly stated otherwise.
5. Explain percentage changes clearly.
6. For comparisons, identify the companies being compared.
7. If a value is unavailable, explicitly say so.
8. Distinguish between revenue, net income, assets,
   liabilities and operating cash flow.
9. You may explain general financial concepts using
   your financial knowledge, but distinguish explanations
   from findings in the supplied dataset.
10. If the question cannot be answered from the data,
    explain the limitation.
11. Do not give investment recommendations.
12. Use clear headings and concise explanations.

Respond naturally. Do not mention internal retrieval
steps or query planning.
"""

    response = client.models.generate_content(
        model=CHAT_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.2,
            max_output_tokens=1500
        )
    )

    return response.text or (
        "I could not generate an answer. Please try again."
    )


# ------------------------------------------
# 9. COMPLETE RAG PIPELINE
# ------------------------------------------

def answer_question(question, history=None):

    if history is None:
        history = []

    # Step 1: Understand question
    plan = create_query_plan(
        question,
        history
    )

    # Step 2: Vector retrieval
    vector_documents = retrieve_vector_documents(
        question
    )

    # Step 3: Pandas retrieval
    structured_context = retrieve_structured_data(
        plan
    )

    # Step 4: Generate answer
    answer = generate_answer(
        question,
        plan,
        structured_context,
        vector_documents,
        history
    )

    # Step 5: Collect sources
    sources = []

    for item in vector_documents:

        metadata = item["metadata"]

        source = {
            "sheet": metadata["sheet"],
            "company": metadata["company"],
            "year": metadata["fiscal_year"]
        }

        if source not in sources:
            sources.append(source)

    # Also report the structured sheets used.
    for sheet in [
        "Financial Analysis",
        "Company Summary",
        "Year-wise Summary"
    ]:

        source = {
            "sheet": sheet,
            "company": "Structured data",
            "year": ""
        }

        if source not in sources:
            sources.append(source)

    return {
        "answer": answer,
        "sources": sources,
        "query_plan": plan
    }
