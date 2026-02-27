from crewai import Crew, Process
from agents import financial_analyst, verifier, risk_assessor, investment_advisor
from crew_tasks import analyze_financial_document, verification, risk_assessment, investment_analysis

def run_crew(query: str, file_path: str="data/sample.pdf"):
    """To run the whole crew"""
    financial_crew = Crew(
        agents=[verifier, financial_analyst, risk_assessor, investment_advisor],
        tasks=[verification, analyze_financial_document, risk_assessment, investment_analysis],
        process=Process.sequential,
    )
    result = financial_crew.kickoff(inputs={'query': query, 'file_path': file_path})
    return result
