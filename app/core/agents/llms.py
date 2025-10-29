from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from dotenv import load_dotenv
from langchain_deepseek import ChatDeepSeek
from langchain_xai import ChatXAI

# from langchain_xai import ChatXAI


# from langchain_xai import ChatXAI


load_dotenv()

llm_grok = ChatXAI(
    # xai_api_key="YOUR_API_KEY",
    model="grok-4-fast",
    temperature=0.0,
)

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

llm_4_1 = ChatOpenAI(
    model="gpt-4.1",
    temperature=0.0,
)

# llm o4 mini
llm_o4_mini = ChatOpenAI(
    model="o4-mini",
)

deep_seek_chat = ChatDeepSeek(
    model="deepseek-chat",
    temperature=1,
    max_tokens=4048,
    top_p=1,
)

llm_5_mini = ChatOpenAI(
    model="gpt-5-nano",
    temperature=0.0,
)

llm_3_5_turbo = ChatOpenAI(
    model="gpt-4.5",
    temperature=0.0,
)

llm_google_flash_min = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    temperature=0.0,
    max_tokens=1024,
)
# chat = ChatXAI(
#     # xai_api_key="YOUR_API_KEY",
#     model="grok-4-fast-non-reasoning",
#     temperature=0.0,
# )
