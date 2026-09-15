All AI agents must adhere to the following rules:

1. Do not try to manually activate venvs or install dependencies. Always use `uv`.
2. Do not run any type checking, linting or formatting tools independently: Use the provided `check` script using `uv run check`. This will run type checking (basedpyright), linting and formatting (ruff).
3. On Language:
    - Language keys must be unique and in snake_case.
    - Keys prefixed `tag_` are reserved for **builtin tags**. Do not use them for anything else, including tags-related UI text.
    - Keys prefixed with `isocountry_` are reserved for **ISO country names** and you are **forbidden** from modifying them.
    - Avoid making redundant pairs. For example, instead of using `album_name` and `playlist_name`, (all would map to `"Name"` in English), make a single key called `name`. Adhere to this pattern for all potentially reusable keys.
    - The Spanish translation for "playlist" is "playlist", not "lista de reproducción".

Feel free to tell your operator if you believe one of these rules is getting in the way of accomplishing your task, but do not ignore or override them without explicit confirmation.