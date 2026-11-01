lazy import json
lazy import warnings
lazy from collections.abc import Sequence
lazy from pathlib import Path
lazy from typing import final, override


def get_path(lang_code: str) -> Path:
    return Path(f"./languages/{lang_code}.json")


_LF = "\n"


def _load_language_dict(
    lang_code: str, mandatory_keys: set[str] | None = None
) -> tuple[dict[str, str], str]:
    """
    Loads the language dictionary from the given language code.

    Args:
        lang_code (str): The code of the language to load.
        mandatory_keys (set[str] | None): The set of mandatory keys.

    Returns:
        tuple[dict[str, str], str]: The language dictionary and the language name.
    """
    if lang_code not in AVAILABLE_LANGUAGES:
        raise ValueError(f"Language code '{lang_code}' is not supported.")

    if mandatory_keys is None:
        mandatory_keys = {"language_name"}
    else:
        if "language_name" not in mandatory_keys:
            mandatory_keys.add("language_name")

    lang_path = get_path(lang_code)
    with open(lang_path, "r", encoding="utf-8") as f:
        raw: dict[object, object] = dict(json.load(f))  # pyright: ignore[reportAny]

    returned_dict: dict[str, str] = {}
    found_keys: set[str] = set()
    for k, v in raw.items():
        if not (isinstance(k, str)):
            raise TypeError(
                f"Invalid language file @ {lang_path}: key {k} is not a string"
            )
        if not (isinstance(v, str)):
            raise TypeError(
                f"Invalid language file @ {lang_path}: value {v} is not a string"
            )
        found_keys.add(k)
        returned_dict[k] = v

    missing_keys: set[str] = mandatory_keys - found_keys
    if missing_keys:
        raise ValueError(
            f"Invalid language file @ {lang_path}: missing keys {sorted(missing_keys)}"
        )

    returned_dict = dict(sorted(returned_dict.items()))

    with open(lang_path, "w", encoding="utf-8", newline=_LF) as f:
        json.dump(returned_dict, f, indent=4, ensure_ascii=False)
        f.write("\n")

    return returned_dict, returned_dict["language_name"]


DEFAULT_LANGUAGE_CODE = "en"
# Source of truth for which lkeys should exist.

AVAILABLE_LANGUAGES = {"en": "English", "es": "Español"}


@final
class Language:
    """
    Represents a language.

    All attributes are meant to be read-only.

    Attributes:
        code (str): The language code.
        name (str): The language name.
        ldict (dict[str, str]): The language dictionary.
    """

    def __init__(self, code: str = DEFAULT_LANGUAGE_CODE) -> None:
        self._code = code
        self._ldict, self._name = _load_language_dict(
            self._code,
            None
            if self._code == DEFAULT_LANGUAGE_CODE
            else Language.default().get_keys_set(),
        )

    @classmethod
    def default(cls) -> Language:
        return cls(DEFAULT_LANGUAGE_CODE)

    @classmethod
    def get_all_builtin_tags(
        cls, translating_instance: Language | None = None
    ) -> list[str]:
        """
        Returns a list of all builtin tag lkeys.

        If a translating_instance is provided, it will return the translated
        keys instead (i.e. for "tag_punk", it will return "Punk"), in the
        specified Language. If None is provided, it will return the lkeys
        themselves (i.e. "tag_punk", not "Punk").

        Args:
            translating_instance (Language | None): The Language instance to use for
                translating the keys. If None, the default Language will be used.

        Returns:
            list[str]: A list of all builtin tag lkeys.
        """
        return [
            translating_instance.get_phrase(key) if translating_instance else key
            for key in cls.default()._ldict
            if key.startswith("tag_")
        ]

    def get_all_builtin_tags_translated(self) -> list[str]:
        """
        Returns a list of all builtin tag lkeys, translated into this Language.
        """
        return self.__class__.get_all_builtin_tags(translating_instance=self)

    def get_isocountries_dict(self, reverse: bool = False) -> dict[str, str]:
        """
        If reverse is False, it returns a dictionary in the form `{code:name}`
        If reverse is True, it returns a dictionary in the form `{name:code}`

        Args:
            reverse (bool): Whether to reverse the dictionary.

        Returns:
            dict[str, str]: The dictionary mapping ISO 3166-1 alpha-2 codes to
                country names or vice versa.
        """
        if reverse:
            return {
                value: key.removeprefix("isocountry_")
                for key, value in self._ldict.items()
                if key.startswith("isocountry_")
            }
        return {
            key.removeprefix("isocountry_"): value
            for key, value in self._ldict.items()
            if key.startswith("isocountry_")
        }

    @property
    def code(self) -> str:
        return self._code

    @property
    def name(self) -> str:
        return self._name

    def get_ldict_copy(self) -> dict[str, str]:
        return self._ldict.copy()

    @override
    def __str__(self) -> str:
        return self.name

    def get_keys_set(self) -> set[str]:
        return set(self._ldict.keys())

    def get_phrase(self, key: str) -> str:
        """
        Returns the phrase for the given key.
        If the key is not found, it will be returned as a placeholder.

        Args:
            key (str): The key to look up.

        Returns:
            str: The phrase for the given key.
        """
        value = self._ldict.get(key)
        if value is None:
            warnings.warn(
                f"Missing key '{key}' in language '{self._code}'. The key will be returned instead as a placeholder."
            )
            return key
        return value

    def get_composite_phrase(
        self, keys: Sequence[str], sep: str = " ", after: str = ""
    ) -> str:
        """
        Creates a composite phrase from a sequence of keys.

        Args:
            keys (Sequence[str]): The sequence of keys.
            sep (str, optional): The separator to use between keys.
                Defaults to " ".
            after (str, optional): The string to append after the composite phrase.
                Defaults to "".

        Returns:
            str: The composite phrase.
        """
        out = ""
        for k in keys:
            out += self.get_phrase(k)
            if k != k[-1]:
                out += sep
        out += after
        return out

    def get_isocountry_name(self, code: str) -> str:
        """
        Converts an ISO 3166-1 alpha-2 code into the
        country or territory's name in this Language.

        Note that it will not check if the code itself
        is valid. After verifying it has the proper length,
        it will look it up as-is, and will return the placeholder
        lkey "isocountry_{code}" if it's not found.

        Args:
            code (str): The ISO 3166-1 alpha-2 code.

        Returns:
            str: The country or territory's name in this Language.

        Raises:
            ValueError: If the provided string is not exactly two characters long after `.strip()`.
        """
        code = code.strip().lower()
        if len(code) != 2:
            raise ValueError(f"Invalid ISO country code: {code}")
        return self.get_phrase(f"isocountry_{code}")


class ExceptionWithLang(Exception):
    def __init__(self, message_lkey: str, after_message: str = "") -> None:
        self.message_lkey: str = message_lkey
        self.after_message: str = after_message
        super().__init__(message_lkey)

    def get_translated_message(self, lang: Language) -> str:
        return lang.get_phrase(self.message_lkey) + self.after_message
