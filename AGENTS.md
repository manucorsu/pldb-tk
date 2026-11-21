All AI agents must adhere to the following rules:

1. Do not install any additional dependencies that aren't already declared in `pyproject.toml` without permission. If a dependency that is declared in `pyproject.toml` is missing, use `pip install -e .[dev]` with the venv activated.
2. Do not run any type checking, linting or formatting tools independently: Use the provided `check` script by running `check` with the venv activated
3. Language conventions:
    - Language keys must be unique and in `snake_case`.
    - Keys prefixed `tag_` are reserved for **builtin tags**. Do not use them for anything else, including tags-related UI text.
    - Keys prefixed with `isocountry_` are reserved for **ISO country names** and you are **forbidden** from modifying them.
    - Avoid making redundant pairs. For example, instead of using `album_name` and `playlist_name`, (all would map to `"Name"` in English), make a single key called `name`. Adhere to this pattern for all potentially reusable keys.
    - Specific to one language:
        - English (en):
            - "Disc" is always spelled with a c -- never use "Disk".
        - Spanish (es):
            - Use an informal, generic Latin American style, e.g. "Selecciona" instead of "Seleccione" (formal) or "Seleccioná" (informal Rioplatense).
            - The translation for "playlist" is "playlist", never "lista de reproducción".
            - The translation for "album" is "álbum", never "disco".
4. When writing SQLAlchemy code, use modern (>= 2.0) API style.

Feel free to tell your operator if you believe one of these rules is getting in the way of accomplishing your task, but do not ignore or override them without explicit confirmation.