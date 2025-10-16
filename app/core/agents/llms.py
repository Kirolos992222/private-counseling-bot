from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from dotenv import load_dotenv
from langchain_deepseek import ChatDeepSeek


load_dotenv()

llm_4o = ChatOpenAI(
    model="gpt-4o",
    temperature=0.0,
)

llm_google_flash = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    temperature=0.0,
)

llm_google_pro = ChatGoogleGenerativeAI(
    model="gemini-2.5-pro",
    temperature=0.0,
)

llm_4o_mini = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0.0,
)

llm_4_1_mini = ChatOpenAI(
    model="gpt-4.1-mini",
    temperature=0.0,
)


deep_seek_chat = ChatDeepSeek(
    model="deepseek-chat",
    temperature=0,
)
