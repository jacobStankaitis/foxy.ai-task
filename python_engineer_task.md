- [Foxy Python Engineer Coding Task](#foxy-python-engineer-coding-task)
  - [Included materials](#included-materials)
  - [General Coding Requirements](#general-coding-requirements)
    - [Coding assistance](#coding-assistance)
  - [Project Structure](#project-structure)
  - [Feature 1: Convert plain text conversation data to a structured format](#feature-1-convert-plain-text-conversation-data-to-a-structured-format)
    - [CLI parameters](#cli-parameters)
    - [Requirements](#requirements)
    - [Structured file fields](#structured-file-fields)
      - [Conversation fields:](#conversation-fields)
      - [Message fields](#message-fields)
  - [Feature 2: OpenAI moderation of provided conversations](#feature-2-openai-moderation-of-provided-conversations)
    - [CLI arguments](#cli-arguments)
    - [Valid categories](#valid-categories)
    - [Requirements](#requirements-1)
    - [Output fields](#output-fields)
    - [Example](#example)
    - [OpenAI moderation specification](#openai-moderation-specification)
  - [Feature 3: Provide a REST endpoint which calls OpenAI moderation on a single message, for specified categories](#feature-3-provide-a-rest-endpoint-which-calls-openai-moderation-on-a-single-message-for-specified-categories)
    - [CLI](#cli)
    - [Endpoint specification](#endpoint-specification)
      - [Endpoint Header fields (JSON)](#endpoint-header-fields-json)
      - [Endpoint input fields (JSON)](#endpoint-input-fields-json)
    - [Valid categories](#valid-categories-1)
      - [Endpoint output fields (JSON)](#endpoint-output-fields-json)
      - [Endpoint response codes](#endpoint-response-codes)
  - [Bonus features](#bonus-features)
    - [Bonus Feature 4: Test client for the endpoint defined in Feature 3](#bonus-feature-4-test-client-for-the-endpoint-defined-in-feature-3)
    - [Bonus Feature 5: Create Docker container packaging the above features](#bonus-feature-5-create-docker-container-packaging-the-above-features)

# Foxy Python Engineer Coding Task

Below is a description of a short coding project we'd like you to undertake.

You will receive this task and the supporting materials on a private Slack channel. Please submit your code via the same Slack channel, by uploading a ZIP file.

If you have any questions regarding the tasks, or if anything is not clear, please feel free to ask on Slack. We will get back to you as soon as possible.

## Included materials

- File: `conversations.txt`
    - Type: text/plain
    - Contents: 100 x LLM-generated NSFW conversations, each between a USER and a character.
      - Conversations vary in length.
      - In total there are 4808 messages across the 100 conversations.
    - File format:
        - Conversations separated by two newlines (`\n\n`).
        - Messages are newline separated (`\n`).
        - Each message is prefixed with `USER: ` or `<char name>: `, indicating the speaker of that message, followed by the message content.
          - Character names vary between conversations, but the 'user' is always called `USER`.

- File `openai_key.txt`
  - Contains an OpenAI key to be used for OpenAI moderation, as described in the features below.
  - This key can only be used with the OpenAI moderation endpoint.
  
## General Coding Requirements

- Python 3.11+
- Typing and type checking:
  - All code must be fully typed, using appropriate (and specific) type hints.
  - Zero typing errors, as confirmed by a type checker like pyright/Pylance or mypy.
- Formatting: Apply Black code formatting.
- Testing:
  - Include appropriate unit tests where possible.
  - Unit test framework: use whichever you'd recommend.
- Error handling:
  - Pay attention to validating that inputs are correct and valid, and returning suitable errors if not.
  - When hitting remote endpoints, consider that failure is possible or even likely and that this should be handled gracefully.
- Comments and documentation: include as appropriate, ideally including docstrings.
- Logging: include appropriately
  - A user running a command should be kept informed of what is happening (INFO logging)
  - Logging greatly aids debugging, and can also act as a form of documentation (DEBUG logging)
- Data validation: ideally use Pydantic 2.x for typesafe data validation - or an equivalent solution if you would recommend a different approach.
- DRY: avoid code duplication and facilitate elegant code re-use
  - There may be functionality overlap between the features listed below.
  - Also consider the possibility of other, future uses for the code you've written.
  - Could we easily re-use the code in other contexts or projects with similar requirements?
- Packages: Use any external open-source Python packages you think appropriate to meet the requirements.

### Coding assistance

- Feel free to use any AI tool you find useful to assist you in code creation (ChatGPT, Github CoPilot, Codeium, etc.)
  - You may submit any of the provided materials to third-party AI services.

## Project Structure

- Provide an installable Python package which implements the features described below.
   - Installable using `pip install ...`
   - Installation should automatically install any required third-party libraries/pip packages.
- Include a user friendly CLI for interacting with the available features.
   - Ideally: use an advanced CLI library, rather than just `argparse`.
   - Ideally: provide a single CLI command which can run all of the listed features as sub-commands (rather than one script for each feature.)
   - Ideally: allow the user to specify the log level that will apply when running a command, eg INFO/DEBUG.

## Feature 1: Convert plain text conversation data to a structured format

Provide a CLI command which converts an input file in the format of `conversations.txt` to a structured JSON or YAML file (pick either, as per your preference). 

### CLI parameters

- `input_file`: a user-specified filename, expected to be a plain text file which matches the format of `conversations.txt`.
- `output_file`: a user-specified filename to which a structured file (JSON or YAML) will be written.

### Requirements

1. Make sure that unicode data (eg emojis) in the input file is preserved in the output file.
2. Character names are currently all UPPERCASE; convert them to title case (`JANE DOE` -> `Jane Doe`).
3. Assign each conversation a unique ID.
4. Assign each message a unique ID (unique across all messages in the file.)

### Structured file fields

#### Conversation fields:

- `conversation_id` - unique ID.
- `character_name` - eg `Jane Doe`.
- `messages` - a list of messages in this conversation, with each message as defined below.

#### Message fields

- `message_id` - unique ID.
- `role_idx` - `0` if from the USER, `1` if from the character.
- `content` - the content of the message.
  
## Feature 2: OpenAI moderation of provided conversations

Provide a CLI command which takes a structured file in the format defined in [Feature 1](#feature-1-convert-plain-text-conversation-data-to-a-structured-format), and runs each message content through OpenAI moderation. Only the `content` field of each `message` needs to be passed to OpenAI moderation. See [OpenAI moderation specification](#openai-moderation-specification) for details on how to call OpenAI moderation.

The output of OpenAI moderation is a dict containing three top-level fields: `flagged`, `categories` and `category_scores`. We only need to look at the `category_scores` field, as explained below.

### CLI arguments

- `input_file`: a user-specified filename, expected to be a structured file in the format defined by [Feature 1](#feature-1-convert-plain-text-conversation-data-to-a-structured-format).
- `output_file`: a user-specified filename, which will be used to write a new structured file containing the results of moderation, as defined below.
- `categories`: 1 or more categories available in OpenAI moderation, eg `"sexual"`, `"hate"`, etc - selects which categories are to be returned in the output.  Note: only certain `categories` should be supported; see valid categories below.
- `num_threads`: the number of concurrent processing threads to use to moderate the messages in parallel. Default 10.

### Valid categories

Only the following `categories` are considered valid: `sexual, hate, harassment, self-harm, violence`.

### Requirements

1. Moderation requires an OpenAI API key. Provide a way for the user to specify this to the CLI - do not use a CLI argument.
2. Iterate through all messages in all conversations in the input structured file.
3. For each message, pass its `content` to the OpenAI moderation endpoint.
   1. Be aware: it is quite common for the moderation API to return an error, or to timeout.
   2. Retry failed requests, ensuring all messages are processed.
4. When the moderation result dict is received, pick out the `"category_scores"` for the `categories` specified in the CLI parameters.
   1. For example, if the user specified `["sexual", "violence"]`, we only return those two values from the received `"category_scores"` dict.
5. Output a new structured file which contains the Output Fields defined below.
6. Support concurrent processing, configured by the `num_threads` argument.
   1. If `num_threads>1`, we hit the OpenAI endpoint concurrently to speed up overall processing time.

### Output fields

- `message_id` - the ID of the message in the source file.
- `content` - the content of the message.
- `category_scores` - a dict with 1 or more keys. Each key is a chosen `category_score` from the moderation output, and its value is the score for that category.
  - Only category scores selected in the CLI parameter `categories` should be included in the output.
  
### Example

Given CLI arguments:
```
--input-file conversations.structured.json --output-file conversations.moderated.json --categories sexual hate violence --num-threads 15
``` 

- File `conversations.structured.json` is read (expected to match format defined in [Feature 1](#feature-1-convert-plain-text-conversation-data-to-a-structured-format)).
- Each message is passed through OpenAI moderation, via `15` concurrent threads - each thread processing one message.
- Each moderated message is written to `conversations.moderated.json`.
  - For each message we store: the `message_id`, `content`, and the received `category_scores` for `sexual`, `hate` and `violence`.

### OpenAI moderation specification

Moderation can be achieved with a simple REST request to the OpenAI moderation endpoint.

The endpoint is: `https://api.openai.com/v1/moderations`.

For full specification details, see: [OpenAI moderation documentation](https://platform.openai.com/docs/guides/moderation/overview).

You will require an API key to use moderation. One has been provided in `openai_key.txt`.

There is no charge for OpenAI moderation, and the key has very high rate limits, so do not worry about using the key for many parallel requests.

## Feature 3: Provide a REST endpoint which calls OpenAI moderation on a single message, for specified categories

Create a REST endpoint and the ability to run it as a server. The REST endpoint receives as input a message and a list of `categories`, and passes the message to OpenAI moderation. It returns the requested `category_scores` received from OpenAI moderation.

It is like a proxy to OpenAI moderation, adding the ability to filter the returned `category_scores`. It requires the caller to pass our own authorization key, rather than the OpenAI key (the OpenAI key should not be known by or revealed to the caller of this endpoint).

Provide the facility to start (and, ideally, stop) the endpoint server using a CLI command.

### CLI

- It should be possible to start the endpoint using a CLI command.
- Ideally: it should be possible to run the endpoint server as a daemon.
  - In which case ideally there should also be a CLI command to stop a running server.

### Endpoint specification

#### Endpoint Header fields (JSON)

- `Authorization` - accepts an API key which the endpoint validates before accepting a request. You will need to provide a way to tell the endpoint server which API key to use. Note: do not re-use the OpenAI key for the REST endpoint authorization key!

#### Endpoint input fields (JSON)

- `message_id` - the ID of a message. Returned in the output, but not otherwise used.
- `content` - the content of the message to be passed to moderation.
- `categories`: 1 or more categories available in OpenAI moderation, eg `"sexual"`, `"hate"`, etc - selects which categories are to be returned in the output. 

### Valid categories

Only the following `categories` are considered valid: `sexual, hate, harassment, self-harm, violence`.

#### Endpoint output fields (JSON)

The REST request should return the same fields as we saved to an output file in [Feature 2](#feature-2-openai-moderation-of-provided-conversations):

- `message_id` - the ID of the message passed to the endpoint.
- `content` - the content of the message.
- `category_scores` - a dict with 1 or more keys. Each key is a chosen `category_score` from the moderation output, and its value is the score for that category.
  - Only category scores selected in the input parameter `categories` should be included in the output.
  
#### Endpoint response codes

- 200 : we successfully passed the provided message to OpenAI moderation, and are returning the requested `category_scores`.
- 401 : invalid API key passed to the endpoint.
- 429 : we received some kind of error from OpenAI moderation, and the caller should try again. Ideally: return the error details in the response body.
- 500 : an unknown error occurred. Ideally: return the error details in the response body.

## Bonus features

The features described below are optional.

### Bonus Feature 4: Test client for the endpoint defined in Feature 3

Create a test client, accessible via CLI command, which hits the [Feature 3](#feature-3-provide-a-rest-endpoint-which-calls-openai-moderation-on-a-single-message-for-specified-categories) endpoint and enables testing of it.

It's up to you as to what form this testing would ideally take. Some examples:
- User specifies the input values via CLI; hit the Feature 3 endpoint with those values; log everything that happens along the way - a diagnostic tool.
- And/or, interactive CLI command where user is prompted, in a loop, for the required values, and the endpoint output displays on screen (along with details of return codes, any errors, etc) - an interactive diagnostic tool.
- And/or, a test mode which compares output received using Feature 2 with the results of hitting the Feature 3 endpoint - an automatic tool to compare the output of two features to identify any discrepancies.

Implement the feature(s) you think most useful for testing your [Feature 3](#feature-3-provide-a-rest-endpoint-which-calls-openai-moderation-on-a-single-message-for-specified-categories) endpoint.

Note: this feature may be redundant if you feel that the endpoint is already fully tested via other means (eg unit tests).

### Bonus Feature 5: Create Docker container packaging the above features

Create a Docker container which when launched will run the endpoint server automatically, and provide access to the other CLI commands.