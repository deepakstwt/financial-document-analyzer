## Importing libraries and files
from crewai import Task

from agents import financial_analyst, verifier, risk_assessor, investment_advisor
from tools import search_tool, read_data_tool

verification = Task(
    description="Verify the authenticity and relevance of the uploaded document at {file_path}.\n\
Check if it is a valid financial or corporate report.\n\
Ensure it contains actual financial data.",

    expected_output="A confirmation statement indicating whether the document is a valid financial report, including a brief summary of the type of financial data found.",

    agent=verifier,
    async_execution=False
)

analyze_financial_document = Task(
    description="Based on the previous task's output, if the document was rejected by the verifier, explicitly state 'Analysis aborted due to invalid document' and stop.\n\
Otherwise, thoroughly read and analyze the financial document located at {file_path}.\n\
You MUST use your provided tool to extract the text from the document.\n\
Once you have the text, carefully review it to solve the user's specific query: {query}.\n\
Base all of your analysis strictly on the contents of the document. If the document lacks sufficient data to answer the query, clearly state your uncertainty.\n\
Provide a clear, factual, and informative answer.",

    expected_output="""Provide a professionally structured financial analysis report.
- Summarize the relevant data from the document that answers the query.
- Maintain a factual, objective tone.
- Do not hallucinate financial numbers or URLs.
- If data is missing or incomplete, explicitly mention this limitation.
- Format with clear headings and bullet points for readability.""",

    agent=financial_analyst,
    context=[verification],
    async_execution=False,
)

risk_assessment = Task(
    description="Based on the previous task's output, if the analysis was aborted, explicitly state 'Risk assessment aborted due to invalid document' and stop.\n\
Otherwise, perform a structured risk analysis.\n\
Identify both qualitative and quantitative risk factors taking into account the verified financial data and analysis.\n\
Consider the user query: {query} while framing the relevant risks.",

    expected_output="""Create a professional risk assessment report:
- Detail potential market, operational, and financial risks derived from the analysis.
- Outline clear risk profiles based on concrete data.
- Suggest mitigating factors or safe-harbor strategies.
- Do not exaggerate assumptions or use baseless speculation.""",

    agent=risk_assessor,
    context=[analyze_financial_document],
    async_execution=False,
)

investment_analysis = Task(
    description="Based on the previous task's output, if the risk assessment was aborted, explicitly state 'Investment analysis aborted due to invalid document' and stop.\n\
Otherwise, provide balanced, risk-aware investment suggestions.\n\
Address the user's query: {query} directly, using the risk assessment and financial analysis to form your recommendations.\n\
Provide concrete reasoning behind your suggested strategies.",

    expected_output="""Produce a professional investment recommendation report:
- Offer well-researched, diversified suggestions based strictly on verified data.
- Outline concrete reasoning for each recommendation, citing previous task outputs.
- Keep recommendations fully compliant and risk-aware.
- Avoid baseless speculation or promoting high-risk hype without fundamental backing.""",

    agent=investment_advisor,
    context=[risk_assessment],
    async_execution=False,
)