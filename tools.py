## Importing libraries and files
import os
from dotenv import load_dotenv
load_dotenv()

from crewai_tools import tools
from crewai_tools import SerperDevTool

## Creating search tool
search_tool = SerperDevTool()

from langchain_community.document_loaders import PyPDFLoader
from crewai.tools import tool

@tool
def read_data_tool(path: str) -> str:
    """Tool to read data from a pdf file from a path

    Args:
        path (str): Path of the pdf file.

    Returns:
        str: Full extracted text from the Financial Document
    """
    
    if not os.path.exists(path):
        return f"Error: The file at {path} does not exist or could not be found."

    try:
        docs = PyPDFLoader(file_path=path).load()

        full_report = ""
        for data in docs:
            # Clean and format the financial document data
            content = data.page_content
            
            # Remove extra whitespaces and format properly
            while "\n\n" in content:
                content = content.replace("\n\n", "\n")
                
            full_report += content + "\n"
            
        if len(full_report) > 15000:
            full_report = full_report[:15000] + "\n\n[Note: Document truncated for analysis.]"
            
        return full_report
    except Exception as e:
        return f"Error: Failed to read or parse the PDF document. Details: {str(e)}"
