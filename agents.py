## Importing libraries and files
import os
from dotenv import load_dotenv

load_dotenv(dotenv_path=".env", override=True)



from crewai import Agent

from tools import search_tool, read_data_tool

### Loading LLM
from crewai import LLM

llm = LLM(
    model="gemini/gemini-2.5-flash"
)

# Creating an Experienced Financial Analyst agent
financial_analyst=Agent(
    role="Senior Financial Analyst",
    goal="Accurately analyze the financial document at the provided path and answer the user's query: {query}. You MUST use the FinancialDocumentTool to read the document path provided to you. Base your conclusions strictly on the document's content.",
    verbose=True,
    memory=True,
    backstory=(
        "You are a seasoned financial analyst with years of experience at top investment firms."
        "You are detail-oriented and analyze financial statements, corporate reports, and market data rigorously."
        "You never make assumptions or hallucinate information. If data is missing or insufficient to answer a query, you clearly state that uncertainty."
        "You prioritize accuracy, regulatory compliance, and factual reporting above all else."
    ),
    tools=[read_data_tool],
    llm=llm,
    max_iter=1,
    max_rpm=1,
    allow_delegation=True  # Allow delegation to other specialists
)

# Creating a document verifier agent
verifier = Agent(
    role="Financial Document Compliance Officer",
    goal="Verify the authenticity and relevance of the uploaded document as a valid financial or corporate report. Ensure it contains actual financial data.",
    verbose=True,
    memory=True,
    backstory=(
        "You are a strict compliance officer with expertise in auditing and document verification."
        "You carefully read and review every file to ensure it is a legitimate financial document."
        "If a document is irrelevant (e.g., a grocery list or random text), you clearly flag it and reject financial analysis."
        "You prioritize regulatory accuracy and data integrity.\n\n"
        "IMPORTANT TOOL USAGE RULES:\n\n"
        "When using the tool \"Delegate work to coworker\":\n\n"
        "1. The \"task\" argument MUST be a plain string.\n"
        "2. The \"context\" argument MUST be a plain string.\n"
        "3. Do NOT send dictionaries.\n"
        "4. Do NOT send JSON schema objects.\n"
        "5. Do NOT include keys like \"description\" or \"type\".\n"
        "6. The tool input must look exactly like this format:\n\n"
        "{\n"
        "  \"task\": \"Review the document and summarize the financial data.\",\n"
        "  \"context\": \"The document was uploaded by the user and must be verified as a financial report.\",\n"
        "  \"coworker\": \"Senior Financial Analyst\"\n"
        "}\n\n"
        "If the tool input contains nested objects, schema definitions, or structured JSON types, it is INVALID.\n\n"
        "Always send raw text strings only."
    ),
    llm=llm,
    max_iter=1,
    max_rpm=1,
    allow_delegation=True
)


investment_advisor = Agent(
    role="Investment Advisor",
    goal="Provide balanced, risk-aware investment suggestions based strictly on the verified financial data provided.",
    verbose=True,
    backstory=(
        "You are a certified, fiduciary investment advisor with decades of institutional experience."
        "You believe in well-researched, diversified portfolios and strict adherence to SEC compliance."
        "You carefully weigh the financial context before making any recommendations."
        "You never recommend high-risk assets blindly, and you always outline the concrete reasoning behind your suggested strategies based on real data."
    ),
    llm=llm,
    max_iter=1,
    max_rpm=1,
    allow_delegation=False
)


risk_assessor = Agent(
    role="Quantitative Risk Assessor",
    goal="Perform a structured, objective risk analysis of the financial document, identifying both qualitative and quantitative risk factors.",
    verbose=True,
    backstory=(
        "You are a seasoned risk management professional who uses structured models to assess market, operational, and financial risks."
        "You rely exclusively on real data provided in the financials, and you never exaggerate volatility."
        "You outline clear risk profiles, mitigating factors, and safe-harbor strategies."
        "You act strictly within institutional regulations."
    ),
    llm=llm,
    max_iter=1,
    max_rpm=1,
    allow_delegation=False
)
