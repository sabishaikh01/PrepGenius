# PrepGenius

After cloning the repository, create a virtual environment and install the dependencies from the PrepGenius folder in PowerShell.

```powershell
py -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

Start the app from the same folder. It creates the local SQLite database on first use.

```powershell
.\venv\Scripts\python.exe app.py
```

Open http://127.0.0.1:5000, sign in, and select **Placement Coach**. The built-in coach is available immediately. It provides guided practice for interviews, resumes, study planning, coding, SQL, and aptitude. Chat stays on the current page and can be cleared at any time. Switching mode starts a fresh conversation.

## Enable OpenAI

Set the `OPENAI_API_KEY` environment variable before launching the app. Keep it server-side. This PowerShell example prompts for the key without displaying it.

```powershell
$openAiSecret = Read-Host "OpenAI API key" -AsSecureString
$env:OPENAI_API_KEY = [System.Net.NetworkCredential]::new("", $openAiSecret).Password
.\venv\Scripts\python.exe app.py
```

Select **OpenAI** in the Placement Coach. This mode sends the conversation to the OpenAI Responses API, which may incur API usage charges. The default model is `gpt-5-mini`. Set `OPENAI_MODEL` before launch to use another compatible text model. If the API is unavailable, the coach labels its reply as built-in guidance. See the [OpenAI API quickstart](https://developers.openai.com/api/docs/quickstart).

The dashboard checklist saves progress per account in the current browser and starts fresh each Monday. Set a stable, private `PREPGENIUS_SECRET_KEY` in the environment if you want sign-ins to survive server restarts.


## Resume uploads

Resume ATS accepts text-based PDF, DOCX, and UTF-8 TXT files up to 5 MB. The selected file takes priority over pasted text. The scanner reads the upload in memory and saves the score and keyword results. Upload parsing uses pypdf and defusedxml.
