# Code examples

Use the [quickstart environment](quickstart.md#configure-the-bot) and save each script under its displayed filename. Run it with Python in your activated environment. The [examples directory](https://github.com/Sergeydmitr/MatterAio/tree/main/examples) also contains all scripts ready to run.

For a first post or a command handler, see [Send your first post](quickstart.md) and [Build a command bot](bot.md).

## Check authentication {#errors}

Print the bot username or report the cause of a failed request.

```python title="error_handling.py"
--8<-- "error_handling.py"
```

## Read channel history {#pagination}

Read up to 25 posts in pages of 10 from MM_CHANNEL_ID.

```python title="async_pagination.py"
--8<-- "async_pagination.py"
```

## Read a thread {#thread}

Set MM_POST_ID to a post ID. The script prints message text.

```python title="read_thread.py"
--8<-- "read_thread.py"
```

## Add a reaction {#reaction}

Set MM_POST_ID to a test post. This adds a thumbs-up as the bot.

```python title="add_reaction.py"
--8<-- "add_reaction.py"
```

## Find users {#users}

Set MM_QUERY to a search term such as alice.

```python title="search_users.py"
--8<-- "search_users.py"
```

## Upload an attachment {#upload}

Publish a small generated text file in MM_CHANNEL_ID. Save the file ID for the download example.

```python title="upload_file.py"
--8<-- "upload_file.py"
```

## Download a small file {#download}

Set MM_FILE_ID and MM_OUTPUT to the file ID and a new local path. This buffers the file in memory and refuses to overwrite an existing file.

```python title="download_file.py"
--8<-- "download_file.py"
```

## Listen for posts {#listen}

Watch MM_CHANNEL_ID for new post IDs. Press Ctrl+C to stop.

```python title="listen_events.py"
--8<-- "listen_events.py"
```

## Reply to an echo command {#echo}

Send !echo hello in MM_CHANNEL_ID from another account. The bot skips text containing @. Press Ctrl+C to stop.

```python title="echo_bot.py"
--8<-- "echo_bot.py"
```
