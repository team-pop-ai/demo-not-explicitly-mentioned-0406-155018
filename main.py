import os
import json
import uvicorn
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import anthropic

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

def load_json(path, default=None):
    try:
        with open(path) as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return default if default is not None else []

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(request=request, name="index.html", context={})

@app.get("/projects")
async def get_projects():
    projects = load_json("data/projects.json", [])
    return {"projects": projects}

@app.post("/query")
async def process_query(request: Request):
    body = await request.json()
    query = body.get("query", "").strip()
    
    if not query:
        return {"error": "No query provided"}
    
    # Load project and team data
    projects = load_json("data/projects.json", [])
    team_members = load_json("data/team_members.json", [])
    
    # Create context for Claude
    context = f"""
CONSTRUCTION PROJECTS DATABASE:
{json.dumps(projects, indent=2)}

TEAM MEMBERS:
{json.dumps(team_members, indent=2)}
"""
    
    try:
        client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
        
        system_prompt = """You are a construction project intelligence agent. Your job is to answer questions about specific construction projects with precise, structured information.

When answering queries:
1. Always search the project database for relevant information
2. Provide structured responses with clear sections
3. Include specific details like addresses, dates, contact names
4. Format your response as JSON with these fields:
   - project_identified: true/false
   - project_address: string (if identified)
   - current_status: string
   - timeline: string with specific dates
   - next_steps: array of specific actions
   - responsible_parties: array of names and roles
   - additional_details: array of relevant information

Be direct and factual. Avoid generic responses. If you can't find specific project data, say so clearly."""

        msg = client.messages.create(
            model=os.environ.get("ANTHROPIC_MODEL", "claude-3-haiku-20240307"),
            max_tokens=1500,
            system=system_prompt,
            messages=[
                {"role": "user", "content": f"Query: {query}\n\nContext:\n{context}"}
            ]
        )
        
        response_text = msg.content[0].text
        
        # Try to parse as JSON, fallback to structured text
        try:
            response_data = json.loads(response_text)
        except:
            response_data = {
                "project_identified": False,
                "current_status": "Response generated",
                "response": response_text
            }
        
        return {"result": response_data}
        
    except Exception as e:
        return {"error": f"Query processing failed: {str(e)}"}

@app.post("/sms")
async def handle_sms():
    # Simulate SMS endpoint - in real implementation would connect to Twilio/similar
    return {
        "message": "SMS endpoint ready - would integrate with Twilio for real SMS queries",
        "status": "simulated"
    }

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)