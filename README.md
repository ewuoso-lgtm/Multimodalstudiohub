# Multimodal Studio Hub: A User-Friendly Guide

## Project Overview
The Multimodal Studio Hub (MSH) is a website and resource hub, featuring a wealth of resources and information for college instructors who wish to design and implement multimodal projects in English communication courses and for students who wish to view model exemplar projects. 

The website is a "making space", not a static resource list where users can browse real student work, get teaching materials, and examine multimodal assignment step-by-step, learn more about multimodal projects design, including summative and formative assessment of these projects.

### Live App Demo of MSH
https://multimodalsh.streamlit.app

### Features of the Current Website Prototype:
• Search resources by keyword and genre

• Browse student exemplars with instructor commentary

• Lesson plans with objectives, timelines, and materials

• Rubrics for common multimodal projects

• Project space for refining multimodal projects ideas

• Multimoodal Tutor Buddy to assist students in refining multimodal project ideas

## What Prospective Users Need to Know
• If you’re using the hosted app, you only need a web browser:

• Open Multimodal Studio Hub

• You do not need to install Python or provide API keys to use the hosted site. If you want to run your own copy, follow the setup outlined below.

## How to Run Your own Copy
The project’s files do not pin an exact Python version. Python 3.12 or newer is a suitable choice and recommended for a new local setup.

### Step 1: 
Install Python and download or clone the project from GitHub.

### Step 2: 
Open a terminal in the project folder.

### Step 3: 
Install the project packages:

python -m pip install -r requirements.txt

### Step 4: 
Start the app:
streamlit run app.py

### Step 5: 
Open the local address shown in the terminal.

## Optional Setup for Your Own Copy
The app can use API keys for extra features. You only need these if you run your own copy and want those features enabled. The site owner manages keys for the hosted app.

Create .streamlit/secrets.toml in the project folder based on the file shown below. Add only the keys for services you plan to use:
```toml
# Optional: enables feedback from Multimodal Tutor Buddy
GROQ_API_KEY = "your-groq-api-key"
```

Multimodal Tutor Buddy uses the Groq AI service to generate feedback and tutoring responses.

Before running the app, create a free Groq account and generate an API key at:
[https://console.groq.com/](https://console.groq.com/)

Then replace the placeholder value with your key:

`GROQ_API_KEY="your-groq-api-key"`

Without a valid Groq API key, Tutor Buddy feedback features will not function.

Optional: Display current weather and temperature in Chicago.

To enable this feature, obtain a free API key from OpenWeather: [https://openweathermap.org/api](https://openweathermap.org/api)

After creating an account, copy your API key and replace the placeholder value below:

`OPENWEATHER_API_KEY="your-api-key-here"`

If you do not provide a key, the weather feature will be disabled, but the rest of the application will continue to work normally.

```toml
OPENWEATHER_API_KEY = "your-api-key-here"

# Optional for local use; needed for persistent hosted accounts and projects
DATABASE_URL = "postgresql://username:password@your-database-host:5432/your-database"

[app]
base_url = "https://multimodalsh.streamlit.app"
```

Replace the example values with keys and details from the services you use. The example values above are not real credentials. Do not share or commit your secrets file.
You do not need to create database tables yourself; the app creates its tables. For local use, it can fall back to a local database file. For a hosted copy where accounts and projects must persist, configure a persistent PostgreSQL database.

## Using the Multimodal Studio Hub App
## Step 1: 
Open the hosted app or your local copy.
<img width="1080" height="463" alt="Screenshot 2026-12-13 at 8 53 20 PM" src="https://github.com/user-attachments/assets/ee4362bd-7734-40bd-9df4-e81987871a86" />


## Step 2: 
You may decide to “Sign Up” or “Continue as a Guest.” Note that continuing as a guest restricts the prospective user to the About page.

<img width="1075" height="1003" alt="Screenshot 2026-12-13 at 8 28 04 PM" src="https://github.com/user-attachments/assets/5cd07a71-9464-404d-8289-9540b4b067b0" />

<img width="1098" height="521" alt="Screenshot 2026-12-13 at 8 45 32 PM" src="https://github.com/user-attachments/assets/db9858df-c512-4166-a4ec-62b3f25e6352" />

## Step 3: 
First create an account to sign in. During sign-up, choose the role that best describes you: Student or Instructor.

<img width="1125" height="557" alt="Screenshot 2026-12-13 at 8 33 08 PM" src="https://github.com/user-attachments/assets/90985479-aa14-4019-8bfb-451b06adef6a" />


## Step 4: 
Follow the introductory steps shown after signing in.

## Step 5:
Use the sidebar or page picker to open a section:

### Home 
for an introduction and shortcuts.

### Search Resources
to find resources by keyword or genre.

### Browse Exemplars 
to explore sample projects and instructor comments.

### Lesson Plans 
to browse and download teaching plans.

### Rubrics 
to review assessment criteria and download rubrics.

### Project Space 
to create or join a collaborative project.

### About 
for more information about the website project and the founder of the app.

## Step 6: 
In Project Space, use the access granted to you to view, comment on, or edit a project. Managers can manage project members and sharing links.

## Step 7: 
Use Reading preferences in the sidebar to adjust text size and appearance.

## Project Collaboration and Content Management Features
Lesson plans and rubrics can be downloaded in supported formats. Project Space also supports shared links, comments, and project content such as text, image links, video links, and CSV-based charts.

## Optional Features and Keys
• Multimodal Tutor Buddy needs a Groq API key. Without one, Tutor Buddy feedback is unavailable.

• Weather and temperature need an OpenWeather API key. Without one, the greeting still appears, but the weather may show a setup message.

• When using Tutor Buddy, avoid entering names or private information. Text submitted for feedback is sent to Groq.

## Possible Error Messages and Quick Fixes
| Possible Error or Issue | Quick Fix |
| --- | --- |
| “Tutor Buddy is not configured yet” | The app owner needs to add GROQ_API_KEY to the app’s secrets. |
| “Weather setup pending” | The app owner needs to add OPENWEATHER_API_KEY. Weather is optional. |
| User sees weather set to Chicago | Go to the drop down menu “Weather Location,” enter a city and state, or request your browser location. If you allow location access, the coordinates are sent to OpenWeather to look up your city and weather. |
| You can’t sign in, or account/project data disappears | The app owner may need to configure persistent database storage. For a hosted copy, this means setting DATABASE_URL to a persistent PostgreSQL database. |
| A button or text is difficult to read in dark appearance | Switch to the light appearance from the sidebar while the display issue is addressed. |
| A lesson video button appears crowded or overlaps another control | Try the page at a different browser width. If the issue continues, use the lesson content and other available links. |

## Known Issues and limitations
• The app is still being developed. Some content may be sample or placeholder material.

• Project Space uses links for images and videos rather than hosting uploaded media.

• The dark appearance interface or some page controls may need further visual refinement.

## Developers Documentation Guide
For technical setup, deployment, code structure, and more detailed limitations, see [the Developer Guide](docs/dev_guide.md).

## Acknowledgments
This project was developed for HCI 584 (Fall 2026). The project’s specs and early planning files are available in doc/Ewuoso_HCI5840_ProjectSpecs.pdf
