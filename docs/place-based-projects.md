# Place-based lesson plan examples

The Lesson Plans page reads curated place-based examples from `data/place_based_projects.json`. It currently contains no examples, so the page shows an empty map state rather than invented project locations.

Add an entry only when the project description is anonymized and its place information is appropriate to share. Use a city, region, or community context instead of a precise student address. Link only to a lesson plan already listed in `LESSON_PLANS` in `app.py`.

## Entry fields

- `id`: unique short identifier.
- `title`: optional anonymized example title.
- `state`: U.S. state or broad region used by the first location dropdown.\n- `city`: city or more specific place label used by the second location dropdown.\n- `region`: optional broader community or geographic context shown to visitors.
- `latitude` and `longitude`: coordinates appropriate to the stated geographic scale.
- `description`: brief anonymized project summary.
- `project_type`: project format or genre.
- `objectives`: learning objectives shown after a marker is selected.
- `lesson_plan_id`: matching lesson plan `id` from `app.py`.

Do not include student names, contact details, exact home or school addresses, or unpublished work without permission. When an example has no approved location, leave it out of the map data.

Example record shape (replace all example values with reviewed material before adding):

```json
[
  {
    "id": "replace-with-unique-id",
    "title": "Anonymized project example",
    "state": "Replace with approved state or broad region",\n    "city": "Replace with approved city or area",\n    "region": "Optional broader community context",
    "latitude": 0,
    "longitude": 0,
    "description": "Brief anonymized description of the project and its community context.",
    "project_type": "Podcast",
    "objectives": ["Replace with a relevant learning objective"],
    "lesson_plan_id": "podcast-essay-to-audio"
  }
]
```
