import sqlite3
import pandas as pd
from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END
from langchain_openai import ChatOpenAI
import httpx
from collections import defaultdict
from langchain_core.prompts import PromptTemplate

import os

DB_PATH = os.path.join(os.getcwd(), "data", "field_service_2.db")
conn = sqlite3.connect(DB_PATH)

# =========================
# 1. Database setup
# =========================
# conn.close()
conn = sqlite3.connect('field_service_2.db')
conn.close()
conn = sqlite3.connect('field_service_2.db')
df1 = pd.read_sql_query("SELECT * FROM engineer_availability", conn)
df1.to_csv('./check.csv')
df2 = pd.read_sql_query("SELECT * FROM engineers", conn)

# =========================
# 2. LLM setup
# =========================
client = httpx.Client(verify=False)
llm = ChatOpenAI(
    base_url="https://genailab.tcs.in",
    model="azure/genailab-maas-gpt-4o",
    api_key="sk-QibkR-xrOxD2AsMgdaL0Pg",  # Event-only key
    http_client=client
)

# =========================
# 3. Prepare data mappings
# =========================
hash_area = defaultdict(set)
hash_service = defaultdict(set)
hash_name = defaultdict(int)
count = 0

for area, service, name, i_d in zip(df2['current_location'], df2['skillset'], df2['name'], df2['engineer_id']):
    hash_area[area].add(name)
    hash_service[service].add(name)
    hash_name[name] = (count, i_d)
    count += 1

# =========================
# 4. Define shared state schema
# =========================
class Agents(TypedDict, total=False):
    area: str
    service: str
    time: str

    input_text: str
    cleaned_text: str
    classifier_label: str
    classifier_score: float
    final_label: str
    reason: str

# =========================
# 5. Define agent functions
# =========================
def agent_avail(state: Agents):
    area = state.get("area", "")
    service = state.get("service", "")
    time = state.get("time", "")
    
    # print("Agent Availability Node:", area, service)
    
    out = hash_service[service].intersection(hash_area[area])
    return {"avil": out}

def agent_assign(state: Agents):
    area = state.get("area", "")
    service = state.get("service", "")
    time = state.get("time", "")
    
    # print("Agent Assign Node:", area, service)
    
    out = hash_service[service].intersection(hash_area[area])
    
    hash_id = {name: hash_name[name][1] for name in out}
    
    # Build concatenated dataframe for selected engineers
    stack = []
    for i in hash_id.values():
        if not stack:
            stack.append(df1[df1["engineer_id"].str.lower() == i.lower()])
        else:
            stack[-1] = pd.concat([stack[-1], df1[df1["engineer_id"].str.lower() == i.lower()]], ignore_index=True)
    
    # ---------------- JSON Prompt Template ----------------
    template_string = """
You are a helpful assistant reading a dataframe and returning JSON only.

Context dataframe (JSON):
{context}

Request:
Based on the user's name= "{names}" and time_slot="{slot}",
suggest the appropriate available person details.
If for a engineer, for a particular day, if the status is 'Not Available', then skip such engineer data from the available engineer list. 
Return ONLY valid string:
  names:
"""
    prompt_template = PromptTemplate(
        template=template_string,
        input_variables=["context", "names", "slot"]
    )
    
    formatted_prompt = prompt_template.format(
        context=stack[-1].to_json(),
        names=list(hash_id.values()),
        slot=time
    )
    
    # Call LLM
    out_llm = llm.invoke(formatted_prompt)
    
    return {"classifier_label": out_llm.content, "classifier_score": None}

# =========================
# 6. Build and run StateGraph
# =========================
def out_put(area, service, time):
    graph = StateGraph(Agents)

    graph.add_node("agent_avail", agent_avail)
    graph.add_node("agent_assign", agent_assign)

    graph.add_edge(START, "agent_avail")
    graph.add_edge("agent_avail", "agent_assign")
    graph.add_edge("agent_assign", END)

    app = graph.compile()

    sample = {
        "area": area,
        "service": service,
        "time": time
    }

    out = app.invoke(sample)
    print(out.get("classifier_label"))
    return out.get("classifier_label")

# =========================
# 7. Example usage
# =========================
# if __name__ == "__main__":
#     result = out_put("Hyderabad", "cleaning", "10AM")
    # print("Final Result from Agent:", result)
