# Multimodal Studio Hub: A Comprehensive Developer’s Guide for Prospective Users

## 1. Overview and Planning Specifications

The Multimodal Studio Hub is a Streamlit application for college instructors and students working with multimodal projects in English communication and technical communication courses.

It serves as both a resource library and a “making space”: users can explore model projects and teaching materials, and students can develop project ideas with formative guidance.

The project’s planning goals include:

- Making resources searchable by keyword and genre.
- Showing student exemplars with instructor commentary.
- Providing lesson plans and rubrics for common multimodal genres.
- Supporting project planning and collaboration.
- Helping learners think through how a message changes when it moves from one mode to another.
- Providing an interface that supports guest browsing, account-based access, and reading preferences.

The current implementation uses Streamlit for the interface and Python modules for authentication, project collaboration, and Tutor Buddy feedback.

## 2. Final Specification: Implemented Features

This current prototype includes:

| Feature | Description |
| --- | --- |
| Search Resources | Search and filter resources, browse featured resources, and open nested resource details. Reading recommendations and featured resources open within Search Resources and provide a return button. |
| Browse Exemplars | Browse exemplars by genre, including Newsletter. |
| Lesson Plans | Browse lesson plans by category, including Newsletter. |
| Rubrics | Browse rubrics by category, including Website, Podcast, Digital Story, Video Essay, Infographic, Comic, Zine, Poster, and Newsletter. |
| Project Space | Create and collaborate on projects using text, headings, image and video links, and CSV-based charts. Project roles control viewing, commenting, editing, and management. |
| Multimodal Tutor Buddy | Request staged, text-based formative feedback through the Groq API. |
| Accounts and Onboarding | Sign up as a student or instructor, log in, and follow or replay an introductory tutorial. |
| Guest Access | Guests are restricted to the About page. |
| Sharing | Project teams can create invite links with limited roles and a public, read-only link. |
| Appearance and Reading Preferences | Adjust text size and switch between light and dark appearance. |
| Greeting and Weather | Show a Central Time greeting and optional weather information, with browser location or a manual city/state fallback. |

## 3. Installation and Deployment Overview

The app is built with Python and Streamlit. The repository does not pin a specific Python version; therefore, Python 3.12 or newer is a reasonable development choice for new users. Dependencies are listed in `requirements.txt`.

For local development:

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

The app uses optional API keys for Tutor Buddy feedback and weather. Accounts and projects use SQLite locally by default, or PostgreSQL when `DATABASE_URL` is configured. The hosted app should use persistent PostgreSQL storage when account and project data need to survive restarts.

## 4. End-User Interaction and Flow Through Code

### 4a. User experience flow

```mermaid
flowchart TD
    A[Visitor opens app] --> B{Guest access?}
    B -->|Yes| C[About page only]
    B -->|No| D[Welcome and sign-in flow]
    D --> E[Sign up or log in]
    E --> F[Authentication and onboarding]
    F --> G[Hub navigation]
    G --> H[Search Resources]
    G --> I[Browse Exemplars]
    G --> J[Lesson Plans and Rubrics]
    G --> K[Project Space]
    K --> L[Collaborate, share, comment]
    K --> M[Optional Tutor Buddy feedback]
```

### Flow through the Code

1. `app.py` initializes the Streamlit page, CSS, session state, and navigation.
2. Before showing the Hub, it checks for a public project link and guest mode.
3. Signed-out users see the welcome/authentication flow; guests are routed to About.
4. `auth.require_login()` initializes the account database and returns the signed-in user after authentication and onboarding.
5. `app.py` renders the greeting/weather bar and sidebar controls, then routes to the selected page through the `PAGES` mapping.
6. The Project Space page delegates project work to `projects.py`.
7. Tutor Buddy inputs are passed to functions in `multimodal_tutor.py`; returned feedback is kept in Streamlit session state and displayed in the current session.

## 5. Repository Structure

The application’s active entry point is `app.py`. Authentication, collaborative projects, and Tutor Buddy feedback are implemented in separate root-level modules. The `assets/` folder holds images and media used by the interface; `docs/` and `Homework/` contain project and planning materials.

```text
Multimodalstudiohub/
├── .devcontainer/
│   └── devcontainer.json
├── .streamlit/
│   └── config.toml
├── Homework/
│   ├── Isaac Ewuoso Version 1 Progress Report A fv.pdf
│   ├── Isaac Ewuoso Version 1 Progress Report Bfv.pdf
│   ├── README.md
│   └── temp
├── Website Assets Repository/
│   ├── Assets/
│   ├── README.md
│   └── videos/
│       └── images/
│           └── documents
├── assets/
│   ├── about-page-hero.jpg
│   ├── browse-exemplars-hero.jpg
│   ├── comics-thumbnail.jpg
│   ├── digital-story-thumbnail.jpg
│   ├── home-hero.jpg
│   ├── infographic-thumbnail.jpg
│   ├── lesson-plans-hero.jpg
│   ├── login-signup-music.mp3
│   ├── msh-logo.jpg
│   ├── podcast-thumbnail.jpg
│   ├── poster-thumbnail.jpg
│   ├── project-space-hero.jpg
│   ├── rubrics-hero.jpg
│   ├── search-resources-hero.jpg
│   ├── smooth-criminal-coin-toss.gif
│   ├── team-member-1.jpg
│   ├── video-essay-thumbnail.jpg
│   ├── website-thumbnail.jpg
│   └── welcome-msh-hero.jpg
├── data/
│   ├── auth.py
│   ├── auth_demo.py
│   ├── config.toml
│   ├── pages
│   ├── resources.json
│   └── users.db
├── docs/
│   ├── Isaac Ewuoso multimodal Studio Project Spec .pdf
│   ├── README.md
│   ├── architecture-outline.md
│   ├── build-log.md
│   └── interface-layout.md
├── app.py
├── auth.py
├── hello.py
├── multimodal_tutor.py
├── old.py
├── projects.py
├── requirements.txt
├── Isaac Ewuoso Project Spec Version 1 Scope Goal.pdf
├── LICENSE
└── README.md
```

## 6. System Architecture

The app uses a modular Streamlit architecture. `app.py` owns the overall user experience and routes authenticated users to the main sections. `auth.py` handles account access and provides a shared database connection layer. `projects.py` uses that database layer for collaborative work and activity records. Tutor Buddy requests pass from the Project Space interface through `multimodal_tutor.py` to the Groq API. Weather lookups use OpenWeather when configured.

```mermaid
flowchart TD
    Browser[User's browser] --> App[Streamlit application<br/>app.py]
    App --> Auth[Authentication and onboarding<br/>auth.py]
    App --> Projects[Project Space<br/>projects.py]
    App --> Weather[OpenWeather API]
    App --> Location[Browser geolocation<br/>optional permission]
    App --> Secrets[Streamlit Secrets<br/>or environment variables]
    Auth --> DB[(SQLite local fallback<br/>or PostgreSQL)]
    Projects --> DB
    Projects --> Tutor[Tutor feedback logic<br/>multimodal_tutor.py]
    Tutor --> Groq[Groq API<br/>openai/gpt-oss-20b]
    Tutor --> Secrets
```

### Request and Data Flow

| Request and Data Flow | Description |
| --- | --- |
| Browser to Streamlit | The user opens the site and interacts with Streamlit-rendered pages and controls. |
| Application routing | `app.py` handles welcome/guest access, sign-in requirements, sidebar navigation, and the selected page. |
| Authentication | `auth.py` creates or verifies accounts and stores account data in SQLite or PostgreSQL, according to configuration. |
| Project operations | `projects.py` checks membership roles and performs project, content, comment, share-link, and activity operations through the shared database layer. |
| Tutor Buddy | When a user submits a feedback stage, `projects.py` reads the Groq key from secrets and calls a function in `multimodal_tutor.py`. That module builds a bounded text prompt and sends it to Groq. The returned feedback is kept in Streamlit session state for display; it is not written to the project database. |
| Weather and location | The app can request browser location permission and use coordinates for a weather lookup. If location is declined or unavailable, the user can use a manual city/state or the Chicago fallback. OpenWeather access requires its API key. |

### Main Boundaries and Dependencies

| Component | Owns | Communicates with |
| --- | --- | --- |
| `app.py` | Navigation, page rendering, session-level UI state, greeting, weather controls | `auth.py`, `projects.py`, Streamlit, OpenWeather |
| `auth.py` | Account persistence, credential verification, roles, onboarding | SQLite or PostgreSQL |
| `projects.py` | Project access checks and collaborative data operations | `auth.py` database helpers, `multimodal_tutor.py` |
| `multimodal_tutor.py` | Mode profiles, prompt rules, Groq request and response parsing | Groq API |
| Streamlit Secrets/environment | API keys, database URL, app base URL | App and service integrations |
| SQLite/PostgreSQL | Accounts, projects, project blocks, comments, share links, and activity | `auth.py`, `projects.py` |
| Groq and OpenWeather | External AI feedback and weather data | Tutor Buddy and greeting/weather UI respectively |

## 7. Ongoing Deployment and Development

The project is intended to continue evolving. A practical development cycle would include:

- Keep requirements and deployment configuration documented as new integrations are added.
- Add unit tests for pure functions such as search, rubric calculations, text validation, score parsing, and contribution summaries.
- Add integration tests for database operations and role-based access.
- Add regression checks for nested pages, guest restrictions, and share-link behavior.
- Consider separating page data from `app.py` as content grows, while keeping the existing page router simple.
- Add support for new resource formats or project block types through explicit validation and rendering paths.
- Use database migrations when schema changes need to preserve deployed data.

## 8. LLM Implementation: Multimodal Tutor Buddy

Tutor Buddy is a text-based formative coach implemented in `multimodal_tutor.py` and rendered from `projects.py`. It uses the Groq Python client with model `openai/gpt-oss-20b`. The prompt frames remediation as transduction: a learner considers what meaning is kept, lost, and gained when work moves between modes.

### Feedback Stages and Functions

| Stage | Function | Learner input | Feedback purpose |
| --- | --- | --- | --- |
| Mode concept check | `mode_concept_reply()` | Answer to a mode question | Respond to the specific answer using the expected answer and guidance |
| Core message | `core_message_feedback()` | Source summary, learner’s core message, optional author intent | Check purpose, audience, main claim, and essential versus supporting material |
| Transduction plan | `transduction_plan_feedback()` | Source and target modes, core, plan | Identify what is kept, lost, and gained; point out a major mismatch and suggest one design move |
| Design rationale | `design_rationale_feedback()` | Target mode, core, design choice, rationale | Assess how well the rationale connects a choice to audience, message, or mode |
| Draft feedback | `draft_feedback()` | Text description or transcription of a draft | Give a strength, priority revision, and question; check accessibility where relevant |

The UI’s current feedback flow calls the unscored feedback functions. The module also contains scored plan and draft functions that return a JSON result with lens scores. Those scored functions are not currently used by the visible Tutor Buddy interface.

### Prompt Design and Request Handling

| Concern | Current implementation |
| --- | --- |
| Model | `openai/gpt-oss-20b` through Groq |
| Sampling | Temperature `0.2`; low reasoning effort |
| Request limits | 25-second timeout, one retry, stage-specific output-token limits |
| Learner text | Clipped to `MAX_LEARNER_CHARS` (4,000 characters) |
| Mode guidance | Data-driven profiles list affordances, constraints, and possible design moves |
| Feedback constraints | Prompt asks for specific, concise guidance rather than writing the student’s project |
| Error behavior | UI reports missing configuration or a failed request and allows the user to retry |
| Input privacy | Tutor Buddy warns users not to include names or sensitive personal information |

### Request Flow

```mermaid
sequenceDiagram
    actor Learner
    participant UI as Project Space UI (projects.py)
    participant Tutor as Feedback functions (multimodal_tutor.py)
    participant Groq as Groq API
    participant Session as Streamlit session state

    Learner->>UI: Submit a feedback stage
    UI->>UI: Read GROQ_API_KEY from secrets
    UI->>Tutor: Pass stage inputs and API key
    Tutor->>Tutor: Clip text and build prompt/context
    Tutor->>Groq: Send chat completion request
    Groq-->>Tutor: Return text feedback
    Tutor-->>UI: Return feedback
    UI->>Session: Store result for this session
    UI-->>Learner: Display Tutor Buddy feedback
```

The Tutor Buddy sends submitted text to Groq for processing. The code does not persist Tutor Buddy prompts or responses to the project database. Results are stored in Streamlit session state for display during the current session.

### Optional Scored Feedback

The module defines rubric version 1, scores the ideational, interpersonal, and textual lenses from 1–4 (or null when evidence is insufficient), and parses the model response defensively. `score_delta()` and `growth_summary()` can compare score dictionaries across revisions.

These functions provide a foundation for future progress tracking, but scores and revision histories are not currently persisted or displayed by the Project Space UI.

## 9. Interaction Logging and Storage

“Interaction logging” in the current code primarily means Project Space activity logging. It records collaboration actions in the database. It is distinct from Tutor Buddy interaction history: Tutor Buddy inputs and outputs are not stored as a persistent conversation log.

### Logging Flow

```mermaid
flowchart LR
    U[Project member action] --> P[projects.py operation]
    P --> T[Database transaction]
    T --> A[(activity table)]
    A --> V[Activity tab]
    A --> C[Contribution totals]
```

The `_log()` helper inserts an activity row inside the same database transaction as the action. If the action fails before commit, its associated log record is not committed either.

### Storage and Record Structure

| Field | Purpose |
| --- | --- |
| `id` | Activity row identifier |
| `project_id` | Project associated with the action |
| `user_id` | Actor; nullable for schema flexibility |
| `action` | Stable action key, such as `edited_block` |
| `detail` | Short human-readable context, limited to 200 characters by `_log()` |
| `created_at` | Unix timestamp recorded with `time.time()` |

Activity data is stored in the `activity` table, in the same database as project data and accounts. Locally this is SQLite; when `DATABASE_URL` is set, it uses PostgreSQL. Deleting a project cascades to its activity rows.

### Logged Action Types

| Action | Example context |
| --- | --- |
| `created_project` | Project title |
| `added_block`, `edited_block`, `deleted_block`, `moved_block` | Block label or kind |
| `commented` | First 60 characters of the comment |
| `created_link`, `enabled_public_link`, `revoked_link` | Link action |
| `added_member`, `changed_role`, `removed_member` | Member/role context |
| `joined_via_link` | Role used to join |

Full comment text is stored separately in `comments.body`; the activity record keeps only a short excerpt. Activity rows are shown in the project Activity tab, and `contribution_totals()` aggregates counts and last activity by current member.

### Logging Boundaries

- Authentication stores account fields such as `last_login`, failed-attempt count, and lockout time, but it does not maintain a full authentication event history.
- Python’s standard logging is used for operational exceptions, including Tutor Buddy request errors; this is not a durable user-interaction audit log.
- Tutor Buddy feedback content is not stored in the database.
- The current activity log is for collaboration visibility and contribution summaries; it is not a security audit system.

## 10. Main Function Reference

### `app.py`

| Function or symbol | Purpose |
| --- | --- |
| `PAGES` | Maps the main navigation labels to page-rendering functions |
| `page_search()` | Renders Search Resources and its nested recommendations and featured-resource details |
| `page_exemplars()` | Renders exemplar browsing and nested genre pages |
| `page_lessons()` | Renders lesson-plan categories and downloads |
| `page_rubrics()` | Renders rubric categories and downloads |
| `page_project_space()` | Passes the current user to `projects.render_projects_page()` |
| `time_based_greeting()` | Chooses a greeting using Central Time |
| `greeting_weather_bar()` | Combines greeting and weather/location presentation |
| `main()` | Initializes session state, authentication/guest access, sidebar controls, and page routing |

### `auth.py`

| Function | Purpose |
| --- | --- |
| `database_url()` / `using_postgres()` | Resolve whether PostgreSQL is configured |
| `db()` / `init_db()` | Open the configured database and create account schema |
| `create_user()` / `get_user_by_user_id()` | Create or retrieve account records |
| `hash_password()` / `verify_password()` | Hash and verify passwords |
| `authenticate()` | Validate credentials and enforce lockout behavior |
| `require_login()` | Render authentication when needed and return the signed-in user |
| `render_onboarding()` | Show the role-appropriate onboarding flow |
| `logout()` | Clear the active account session and show the sign-out notice |

### `projects.py`

| Function | Purpose |
| --- | --- |
| `init_db()` | Initialize project tables using the configured auth database |
| `_log()` | Add an activity record within the caller’s transaction |
| `can()` / `get_role()` / `_require()` | Check a project member’s access level |
| `create_project()` | Create a project and record its creation |
| `add_block()` / `update_block()` / `delete_block()` / `move_block()` | Manage project content blocks |
| `add_comment()` / `list_comments()` | Store and retrieve project comments |
| `list_activity()` / `contribution_totals()` | Read activity history and calculate member totals |
| `create_link()` / `revoke_link()` / `redeem_link()` | Manage project sharing |
| `handle_shared_link()` / `redeem_pending_share()` | Process share links before and after sign-in |
| `render_projects_page()` | Render Project Space, collaboration tabs, and Tutor Buddy controls |
| `_run_tutor_feedback()` | Read the Tutor Buddy key, call a feedback function, and keep its result in session state |

### `multimodal_tutor.py`

| Function | Purpose |
| --- | --- |
| `_clip()` | Trim learner text to the configured maximum |
| `_profile()` | Return a mode profile or a generic fallback |
| `_reply()` | Make the Groq chat completion request |
| `core_message_feedback()` | Review the learner’s identification of the source’s core message |
| `transduction_plan_feedback()` | Review the learner’s plan for moving work into a target mode |
| `design_rationale_feedback()` | Review the reasoning behind a design choice |
| `draft_feedback()` | Review a text description or transcription of a draft |
| `*_feedback_scored()` | Return feedback plus scores for three lenses |
| `_parse_scored()` | Parse and validate scored JSON with a text-only fallback |
| `score_delta()` / `growth_summary()` | Compare lens scores across revisions |

## 11. Deployment and Configuration

### Dependencies and Startup

The current `requirements.txt` includes Streamlit, Authlib, PDF/DOCX libraries, PostgreSQL support, Groq, and `streamlit-js-eval`. Version constraints are minimums or ranges rather than a full lockfile. The repository does not pin an exact Python version.

For a local run:

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

### Secrets and Environment Configuration

For local Streamlit development, create `.streamlit/secrets.toml`. Add only the settings needed for enabled features:

Optional: Display current weather and temperature in Chicago.

To enable this feature, obtain a free API key from OpenWeather: [https://openweathermap.org/api](https://openweathermap.org/api)

After creating an account, copy your API key and replace the placeholder value below:

`OPENWEATHER_API_KEY="your-api-key-here"`

If you do not provide a key, the weather feature will be disabled, but the rest of the application will continue to work normally.

```toml
GROQ_API_KEY = "your-groq-api-key"
```

Multimodal Tutor Buddy uses the Groq AI service to generate feedback and tutoring responses.

Before running the app, create a free Groq account and generate an API key at:
[https://console.groq.com/](https://console.groq.com/)

Then replace the placeholder value with your key:

`GROQ_API_KEY="your-groq-api-key"`

Without a valid Groq API key, Tutor Buddy feedback features will not function.

```toml
OPENWEATHER_API_KEY = "your-api-key-here"
DATABASE_URL = "postgresql://username:password@host:5432/database"

[app]
base_url = "https://your-deployment.example"
```

Do not commit real credentials. The app reads Groq and OpenWeather keys from Streamlit secrets. Database configuration can be read from the environment or Streamlit secrets. The `[app] base_url` setting is used to form complete project share URLs.

### Deployment Settings

| Setting | Required when | Notes |
| --- | --- | --- |
| `GROQ_API_KEY` | Tutor Buddy feedback is enabled | Store in deployment secrets; do not expose it in the UI or repository |
| `OPENWEATHER_API_KEY` | Weather lookup is enabled | Greeting remains available if weather is not configured |
| `DATABASE_URL` | Persistent hosted accounts and projects are needed | Use a managed PostgreSQL database for durable hosted storage |
| `[app] base_url` | Share links should contain the public app address | Set to the deployment’s canonical URL |

On Streamlit Community Cloud, add these values in the app’s Secrets settings. For other hosts, provide equivalent environment variables or secret-manager values. A hosted deployment using local SQLite may lose its database when the runtime is replaced, so PostgreSQL is recommended for persistent accounts and projects.

### Configuration Checklist

- Confirm that the deployment starts `app.py`.
- Install dependencies from `requirements.txt`.
- Add the API keys required by enabled features.
- Configure PostgreSQL and `DATABASE_URL` for persistent hosted data.
- Set `[app] base_url` to the deployed app URL if project sharing is used.
- Confirm location permission and manual weather fallback behavior.
- Keep credentials and database files out of version control.

## 12. Known Issues and Limitations

### Minor

- Some resources and exemplar content may still be sample or placeholder material.
- The app’s custom dark appearance and some Streamlit controls need further visual refinement across browser sizes.
- CSV charts accept bounded amounts of data; they are intended for project examples rather than large datasets.

### Major or Operational

- **Persistent storage:** SQLite is the local fallback. Hosted deployments that need durable accounts and projects should configure PostgreSQL through `DATABASE_URL`.
- **Tutor Buddy availability:** Feedback requires a valid Groq API key and network access. If the API request fails, the user sees a recoverable error and can retry.
- **Text-only feedback:** Tutor Buddy evaluates descriptions or transcriptions. It does not inspect uploaded images or audio directly.
- **External media:** Project Space stores image and video links rather than hosting uploaded media files.
- **Weather:** Weather display requires an OpenWeather API key. If location lookup is unavailable or declined, the app falls back to Chicago or a manually entered city and state.

### Computational Considerations

The app is designed for a small to moderate instructional setting. Project views refresh periodically for collaboration; large project lists or high concurrent use may require query and refresh optimization. Tutor Buddy requests are bounded by input length and response timeouts, but API latency and availability remain external dependencies.

## 13. Future Work

Possible extensions include:

- Add automated unit and integration tests for authentication, access control, project editing, share links, search, and nested navigation.
- Expand the resource catalog and add content-management tools for instructors.
- Add direct image or audio analysis through models that support those inputs, while retaining the current text-based path.
- Persist Tutor Buddy feedback and rubric scores by project revision if users need longitudinal progress reports.
- Add admin tools for managing resources, account support, and project cleanup.
- Improve accessibility and browser-based visual testing for dark appearance, controls, and small screens.
- Add database migrations and operational monitoring as usage grows.

This website has not yet been evaluated with actual users and requires usability testing with students and instructors in English communication and technical communication courses, who are the target audience.
