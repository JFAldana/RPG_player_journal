# RPG Player Journal Microservice

## Overview

The RPG Player Journal is an independent REST API microservice developed for the RPG Campaign Assistant as part of Oregon State University's CS361 Software Engineering I course.

The microservice allows players to create, retrieve, update, delete, and search personal journal entries associated with their RPG campaigns.

Journal entries are separated by Discord user, Discord server, and campaign. Unlike the Quest Tracker microservice, journal entries are intended for individual use rather than shared party management.

Although designed for integration with a Discord bot, the microservice can be used independently by any application capable of sending HTTP requests and processing JSON responses.

**Developer:** JoeFrank Aldana

## Features

- Personal journal entry creation.
- Individual journal entry retrieval.
- Campaign-specific journal listings.
- Partial updates to journal titles and content.
- Journal entry deletion.
- Keyword searches across titles and content.
- Case-insensitive ASCII text searching.
- Player, server, and campaign data isolation.
- Automatic creation and modification timestamps.
- Persistent SQLite database storage.
- Seven REST API endpoints.
- 40 automated regression tests.

## Technologies

| Technology | Purpose |
|---|---|
| Python 3.11 | Primary programming language |
| Flask | REST API framework |
| SQLite | Persistent relational database |
| JSON | Inter-service data exchange |
| HTTP | Microservice communication protocol |
| unittest | Automated testing framework |

## Installation

### Prerequisites

- Python 3.11 or a compatible Python 3 version
- pip
- Git

### 1. Clone the repository

```bash
git clone https://github.com/JFAldana/RPG_player_journal.git
cd RPG_player_journal
```

### 2. Create a virtual environment

Windows:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

## Running the Microservice

From the root of the repository, run:

```bash
python app.py
```

The microservice runs locally at:

```text
http://127.0.0.1:5003
```

The SQLite database, `player_journal.db`, is automatically created if it does not already exist.

Existing journal entries are preserved when the microservice restarts.

To verify that the service is running, send a GET request to:

```text
http://127.0.0.1:5003/health
```

Expected response:

```json
{
    "status": "online"
}
```

## Microservice Communication Contract

### Communication Protocol

The Player Journal uses a synchronous HTTP request-response communication model.

Client applications communicate with the microservice through its REST API. Clients do not directly access the SQLite database or import the microservice's database functions.

### Base URL

```text
http://127.0.0.1:5003
```

### Request Format

POST and PATCH requests must contain a JSON object and include the following HTTP header:

```text
Content-Type: application/json
```

GET and DELETE requests use URL path parameters and query parameters.

### Journal Scope

All journal operations require the following three identifiers:

| Parameter | Data Type | Description |
|---|---|---|
| `discord_user_id` | String | Discord user who owns the journal entry |
| `discord_guild_id` | String | Discord server associated with the journal |
| `campaign_id` | Positive integer | Campaign associated with the journal |

Campaign IDs may also be supplied as numeric strings.

These identifiers establish the scope of each journal operation. Journal entries can only be retrieved, modified, or deleted when the supplied identifiers match the stored record.

The health check endpoint does not require these identifiers.

### Response Format

Successful requests return JSON objects containing the requested data or a confirmation message.

Example:

```json
{
    "message": "Journal entry created successfully.",
    "entry_id": 1
}
```

Handled errors return a JSON object containing an error message.

Example:

```json
{
    "error": "Journal entry not found."
}
```

Client applications should inspect the HTTP status code before processing the response.

### HTTP Status Codes

| Status Code | Meaning |
|---|---|
| 200 OK | Request completed successfully |
| 201 Created | Journal entry created successfully |
| 400 Bad Request | Missing or invalid request data |
| 404 Not Found | Journal entry does not exist or does not match the supplied scope |

Unexpected server errors may return other HTTP status codes.

## API Reference

All journal endpoints require the three journal scope identifiers in addition to any parameters listed below.

| Method | Endpoint | Additional Input | Success |
|---|---|---|---|
| GET | `/health` | None; scope not required | 200 |
| POST | `/entries` | `title`, `content` | 201 |
| GET | `/entries` | None | 200 |
| GET | `/entries/{entry_id}` | Entry ID | 200 |
| PATCH | `/entries/{entry_id}` | Entry ID, `title` and/or `content` | 200 |
| DELETE | `/entries/{entry_id}` | Entry ID | 200 |
| GET | `/entries/search` | `keyword` | 200 |

For POST and PATCH requests, scope identifiers are supplied in the JSON body.

For GET and DELETE requests, scope identifiers are supplied as URL query parameters.

### Create Entry

`POST /entries`

Creates a new journal entry and returns its automatically generated entry ID.

Both title and content must be nonempty strings.

Duplicate journal titles are permitted.

### Retrieve Entry

`GET /entries/{entry_id}`

Retrieves a specific journal entry.

Returns HTTP 404 if the entry does not exist or does not match the supplied journal scope.

### List Entries

`GET /entries`

Returns all journal entries matching the supplied user, guild, and campaign identifiers.

Entries are sorted from newest to oldest using their creation timestamps and entry IDs.

If no entries exist, the service returns:

```json
{
    "entries": []
}
```

### Update Entry

`PATCH /entries/{entry_id}`

Updates the title, content, or both.

Fields that are omitted or supplied as null remain unchanged. At least one non-null field must be provided.

Updated fields must contain nonempty strings.

The `updated_at` timestamp is automatically updated when the operation succeeds.

### Delete Entry

`DELETE /entries/{entry_id}`

Permanently deletes the specified journal entry.

Returns HTTP 404 if the entry does not exist or does not match the supplied journal scope.

### Search Entries

`GET /entries/search`

Searches journal titles and content for a supplied keyword.

Search behavior:

- Case-insensitive for ASCII text.
- Matches partial words and substrings.
- Treats characters such as `%` and `_` literally.
- Searches only entries matching the supplied journal scope.
- Returns matching entries from newest to oldest.
- Returns an empty list if no matches are found.

The search keyword must be a nonempty string.

## Programmatic Communication Examples

The following examples demonstrate how an external application can programmatically request and receive data from the Player Journal microservice.

These examples use Python's standard library and do not require additional client-side dependencies.

### HTTP Request Helper

```python
import json
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from urllib.parse import urlencode

BASE_URL = "http://127.0.0.1:5003"

SCOPE = {
    "discord_user_id": "102",
    "discord_guild_id": "10001",
    "campaign_id": 1
}


def send_request(method, endpoint, payload=None):

    data = None

    if payload is not None:
        data = json.dumps(payload).encode("utf-8")

    request = Request(
        BASE_URL + endpoint,
        data=data,
        headers={"Content-Type": "application/json"},
        method=method
    )

    try:
        with urlopen(request, timeout=5) as response:
            return response.status, json.loads(
                response.read().decode("utf-8")
            )

    except HTTPError as error:
        return error.code, json.loads(
            error.read().decode("utf-8")
        )
```

### Example 1: Create a Journal Entry

```python
payload = {
    **SCOPE,
    "title": "Hidden Passage",
    "content": "We discovered a hidden passage beneath the castle."
}

status, response = send_request(
    "POST",
    "/entries",
    payload
)

if status != 201:
    raise RuntimeError(response)

entry_id = response["entry_id"]

print(status)
print(response)
```

Example response:

```json
{
    "message": "Journal entry created successfully.",
    "entry_id": 1
}
```

The generated entry ID may differ depending on existing database records.

### Example 2: Retrieve a Journal Entry

```python
params = urlencode(SCOPE)

status, response = send_request(
    "GET",
    f"/entries/{entry_id}?{params}"
)

if status == 200:
    entry = response["entry"]

    print(entry["title"])
    print(entry["content"])
else:
    print(response["error"])
```

Example response:

```json
{
    "entry": {
        "entry_id": 1,
        "discord_user_id": "102",
        "discord_guild_id": "10001",
        "campaign_id": 1,
        "title": "Hidden Passage",
        "content": "We discovered a hidden passage beneath the castle.",
        "created_at": "2026-12-04 22:00:00",
        "updated_at": "2026-12-04 22:00:00"
    }
}
```

The timestamps and entry ID will vary.

This example demonstrates how a client application programmatically receives a JSON response and extracts individual fields.

### Example 3: List Journal Entries

```python
status, response = send_request(
    "GET",
    f"/entries?{urlencode(SCOPE)}"
)

if status == 200:
    for entry in response["entries"]:
        print(entry["entry_id"], entry["title"])
else:
    print(response["error"])
```

### Example 4: Update a Journal Entry

```python
payload = {
    **SCOPE,
    "content": "The passage leads to an underground chamber."
}

status, response = send_request(
    "PATCH",
    f"/entries/{entry_id}",
    payload
)

print(status)
print(response)
```

Expected response:

```json
{
    "message": "Journal entry updated successfully.",
    "entry_id": 1
}
```

The original title remains unchanged.

### Example 5: Search Journal Entries

```python
params = urlencode({
    **SCOPE,
    "keyword": "underground"
})

status, response = send_request(
    "GET",
    f"/entries/search?{params}"
)

if status == 200:
    for entry in response["entries"]:
        print(entry["title"])
        print(entry["content"])
else:
    print(response["error"])
```

Using `urlencode()` ensures that search keywords containing spaces or special characters are properly encoded.

### Example 6: Delete a Journal Entry

```python
status, response = send_request(
    "DELETE",
    f"/entries/{entry_id}?{urlencode(SCOPE)}"
)

print(status)
print(response)
```

Expected response:

```json
{
    "message": "Journal entry deleted successfully.",
    "entry_id": 1
}
```

Subsequent requests to retrieve the deleted entry return HTTP 404.

These examples assume the preceding operations completed successfully. Client applications should check each response status before continuing.

## UML Sequence Diagram

The following sequence diagram demonstrates how a client application requests a journal entry and receives a response from the microservice.

```mermaid
sequenceDiagram
    participant Client as Client Application
    participant API as Flask REST API
    participant Logic as Database Logic
    participant DB as SQLite Database

    Client->>API: GET /entries/1 with scope parameters
    API->>API: Validate journal scope

    alt Invalid scope
        API-->>Client: HTTP 400 + JSON error
    else Valid scope
        API->>Logic: get_entry(1, user_id, guild_id, campaign_id)
        Logic->>DB: Query entry using all four identifiers
        DB-->>Logic: Matching record or no record
        Logic-->>API: Entry dictionary or None

        alt Entry found
            API-->>Client: HTTP 200 + JSON entry
        else Entry not found
            API-->>Client: HTTP 404 + JSON error
        end
    end
```

## Database Design

The microservice uses a single SQLite table named `journal_entries`.

| Column | Data Type | Description |
|---|---|---|
| `entry_id` | INTEGER | Auto-incrementing primary key |
| `discord_user_id` | TEXT | Journal owner |
| `discord_guild_id` | TEXT | Associated Discord server |
| `campaign_id` | INTEGER | Associated campaign |
| `title` | TEXT | Journal entry title |
| `content` | TEXT | Journal entry content |
| `created_at` | TEXT | Creation timestamp |
| `updated_at` | TEXT | Most recent modification timestamp |

All columns are required.

The database automatically generates entry IDs and initial timestamps.

A composite index named `idx_journal_owner` supports queries using the Discord user ID, Discord guild ID, and campaign ID.

All SQL operations involving existing journal entries enforce ownership and campaign separation through their WHERE clauses.

The microservice maintains its own independent database and does not directly access the Quest Tracker database.

## Project Structure

```text
RPG_player_journal/
    app.py
    database.py
    test_app.py
    requirements.txt
    README.md
    .gitignore
```

| File | Description |
|---|---|
| `app.py` | Flask application, input validation, and REST API endpoints |
| `database.py` | Database initialization and journal management functions |
| `test_app.py` | Automated regression tests |
| `requirements.txt` | Required Python dependencies |
| `README.md` | Project documentation and communication contract |
| `.gitignore` | Excludes local environment and database files |

The SQLite database is generated locally and is not intended to be committed to the repository.

## Automated Testing

The microservice includes 40 automated regression tests using Python's built-in unittest framework and Flask's test client.

Run the complete test suite using:

```bash
python -m unittest test_app -v
```

Expected result:

```text
Ran 40 tests in X.XXXs

OK
```

### Test Coverage

| Category | Number of Tests |
|---|---:|
| Health check | 1 |
| Create entry | 8 |
| Retrieve entry | 5 |
| List entries | 5 |
| Update entry | 8 |
| Delete entry | 5 |
| Search entries | 8 |
| **Total** | **40** |

Each test uses an isolated temporary SQLite database.

Running the test suite does not require starting the Flask server and does not modify the application's persistent database.

The tests verify CRUD operations, input validation, partial updates, journal ordering, ownership filtering, server and campaign isolation, and keyword search behavior.

## Known Limitations

This microservice is intended for local development and trusted client applications.

- The Flask server is bound to localhost.
- API authentication is not currently implemented.
- The microservice trusts user, guild, and campaign identifiers supplied by the client.
- Campaign existence and membership are not independently verified.
- Client applications are responsible for validating user identity and campaign membership.
- Deleted journal entries cannot be recovered.
- Journal entry revision history is not maintained.
- Case-insensitive searching is limited to SQLite's default ASCII case conversion.
- Pagination is not currently implemented.

The microservice should not be exposed directly to the public internet in its current form.

## Future Development

Potential future improvements include:

- API key authentication.
- Journal entry categories and tags.
- Journal entry revision history.
- Soft deletion and entry recovery.
- Journal export functionality.
- Pagination for large journals.
- Full-text search.
- Unicode-aware case-insensitive searching.
- Optional journal entry sharing.
- Containerized deployment.

## Acknowledgements

This microservice was developed by JoeFrank Aldana for Oregon State University's CS361 Software Engineering I course.