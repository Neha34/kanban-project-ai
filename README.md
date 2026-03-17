# Kanban Studio

A personal Kanban board with an AI assistant that can read your board, answer questions, and make changes on your behalf — all through a chat interface.

---

## What you get

- A Trello-style board with 5 columns and draggable cards
- Rename columns, add cards, move cards, edit cards, delete cards
- Create multiple boards and switch between them with the board dropdown
- Everything is saved — your boards persist between sessions
- Multiple user accounts, each with their own private boards
- AI chat sidebar powered by OpenRouter — ask the AI to explain your board, create tasks, move cards, or reorganise your work

---

## Before you start

You need two things installed on your computer. Both are free.

### 1. Docker Desktop

Docker is the software that runs the app. You do not need to know what Docker is — just install it and leave it running.

**Mac:**
1. Go to https://www.docker.com/products/docker-desktop/
2. Click **Download Docker Desktop for Mac**
3. Open the downloaded `.dmg` file and drag Docker to your Applications folder
4. Open Docker from Applications — you will see a whale icon appear in your menu bar
5. Wait until the whale stops animating (this means Docker is ready)

**Windows:**
1. Go to https://www.docker.com/products/docker-desktop/
2. Click **Download Docker Desktop for Windows**
3. Run the installer and follow the prompts (keep all default options)
4. Restart your computer when asked
5. Open Docker Desktop from the Start menu — wait until it says "Docker Desktop is running" in the bottom-left corner

**Linux:**
Follow the guide for your distro at https://docs.docker.com/engine/install/ then run:
```
sudo systemctl start docker
sudo usermod -aG docker $USER
```
Log out and back in after running those commands.

---

### 2. An OpenRouter API key (free)

The AI assistant needs an API key to work. The key is free.

1. Go to https://openrouter.ai and click **Sign up**
2. Create a free account (you can sign in with Google)
3. Once logged in, go to **Keys** in the left sidebar (or visit https://openrouter.ai/keys)
4. Click **Create key**, give it any name (e.g. "Kanban Studio"), and click **Create**
5. Copy the key — it starts with `sk-or-v1-...`
6. Keep this key somewhere safe; you will need it in the next step

> The app uses the `openai/gpt-oss-120b:free` model which is completely free and requires no payment details.

---

## Getting the project

If someone sent you a zip file of this project, unzip it to a folder on your computer — for example `Documents/kanban-studio`.

If you are downloading from GitHub, click the green **Code** button and choose **Download ZIP**, then unzip it.

---

## Setting up your API key

1. Open the project folder (`kanban-studio` or whatever you named it)
2. Find the file called `.env` — it is in the top-level folder
   > On Mac and Linux, files starting with a dot are hidden by default. In Finder, press **Command + Shift + .** to show hidden files. On Windows, go to View → Show → Hidden items.
3. Open `.env` with any text editor (Notepad on Windows, TextEdit on Mac)
4. You will see this line:
   ```
   OPENROUTER_API_KEY=
   ```
5. Paste your key after the `=` sign so it looks like:
   ```
   OPENROUTER_API_KEY=sk-or-v1-your-key-here
   ```
6. Save and close the file

---

## Running the app

### Mac

1. Open **Terminal** (press Command + Space, type "Terminal", press Enter)
2. Type the following and press Enter to navigate to the project folder:
   ```
   cd ~/Documents/kanban-studio
   ```
   (Replace `kanban-studio` with whatever your folder is called)
3. Run the start script:
   ```
   bash scripts/start-mac.sh
   ```
4. The first time you run this, it will take 3–5 minutes to download and build everything. You will see a lot of text — this is normal.
5. When you see a line containing `Uvicorn running on http://0.0.0.0:8000`, the app is ready.
6. Open your browser and go to: **http://localhost:8000**

### Windows

1. Make sure Docker Desktop is open and running
2. Open **PowerShell** — press the Windows key, type "PowerShell", and press Enter
3. Navigate to the project folder:
   ```
   cd "$HOME\Documents\kanban-studio"
   ```
   (Replace `kanban-studio` with whatever your folder is called)
4. Run the start script:
   ```
   .\scripts\start-windows.ps1
   ```
   If you see an error about execution policy, first run this command and then try again:
   ```
   Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
   ```
5. The first run will take 3–5 minutes. When you see `Uvicorn running on http://0.0.0.0:8000`, the app is ready.
6. Open your browser and go to: **http://localhost:8000**

### Linux

1. Open a terminal
2. Navigate to the project folder:
   ```
   cd ~/Documents/kanban-studio
   ```
3. Run the start script:
   ```
   bash scripts/start-linux.sh
   ```
4. When you see `Uvicorn running on http://0.0.0.0:8000`, open your browser and go to: **http://localhost:8000**

---

## Using the app

### Logging in

When you first open the app, you will see a login screen.

A default account is already created for you:
- **Username:** `user`
- **Password:** `password`

You can also create your own account by clicking **Create one** below the sign-in form.

### Managing boards

- **Switch boards** — click the board dropdown in the header to see all your boards and switch between them
- **Create a board** — open the board dropdown and fill in the "New board" form at the bottom
- **Rename a board** — click the board name in the top-left of the header to edit it inline
- **Delete a board** — open the board dropdown, hover over a board, and click the × that appears (you must have at least two boards to delete one)

### The Kanban board

- **Rename a column** — click on the column title and type a new name
- **Add a card** — click **+ Add a card** at the bottom of any column
- **Move a card** — click and drag anywhere on the card to move it to another column or position
- **Edit a card** — hover over a card and click **Edit** to update its title or details
- **Delete a card** — hover over a card and click **Delete**

### The AI chat sidebar

- Click the **AI Chat** button in the bottom-right corner to open the chat panel
- Type a message and press **Enter** (or click the send button)
- The AI can see your entire board and can make changes for you

**Example things to ask:**
- *"What cards do I have in the Backlog?"*
- *"Create a new card in In Progress called 'Fix login bug'"*
- *"Move the card about analytics to Done"*
- *"Which column has the most cards?"*

> If the AI responds with "rate-limited", just wait 10–20 seconds and try again. This is a limitation of the free model tier.

- Click the **—** button in the chat header to minimise the sidebar back to a small button

---

## Stopping the app

### Mac / Linux

Press **Control + C** in the terminal window where the app is running.

Or open a new terminal, navigate to the project folder, and run:
```
bash scripts/stop-mac.sh
```
(Use `stop-linux.sh` on Linux)

### Windows

Press **Control + C** in the PowerShell window.

Or open a new PowerShell window, navigate to the project folder, and run:
```
.\scripts\stop-windows.ps1
```

---

## Starting again after a restart

Every time you want to use the app after restarting your computer:

1. Make sure **Docker Desktop is open** and running (wait for it to fully start)
2. Run the start script for your OS (same as above)
3. Go to **http://localhost:8000**

Your data is saved inside the Docker container. As long as you stop and start the container using the scripts (rather than deleting it), your board will be right where you left it.

---

## Troubleshooting

**"Cannot connect to the Docker daemon"**
Docker Desktop is not running. Open it from your Applications (Mac) or Start menu (Windows) and wait for it to fully start before running the script again.

**The page shows "Frontend not built"**
The Docker build did not complete successfully. Stop the container and run the start script again.

**The AI says "AI model is rate-limited"**
The free AI model has usage limits. Wait 15–30 seconds and send your message again.

**The AI says "AI service not configured"**
Your API key is missing or not saved correctly. Double-check the `.env` file — make sure there are no spaces around the `=` sign and the key starts with `sk-or-v1-`.

**Port 8000 is already in use**
Another app on your computer is using port 8000. Stop the other app, or run the stop script first and then the start script again.

**Windows: "execution of scripts is disabled"**
Run this in PowerShell first:
```
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```
Then run the start script again.

---

## Project structure (for the curious)

```
kanban-studio/
├── backend/          Python/FastAPI server and database
├── frontend/         Next.js web app
├── scripts/          Start and stop scripts for each OS
├── docs/             Architecture and planning documents
├── Dockerfile        Instructions for building the app container
└── .env              Your API key goes here (never share this file)
```
