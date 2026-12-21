"""Notebook authorship survives serialization and file round trips."""

import json

import pytest

from lateralus_lang.notebook import NOTEBOOK_FORMAT_VERSION, Notebook


@pytest.mark.parametrize("author", ["Ada Lovelace", "Nguy\u1ec5n An", ""])
def test_author_survives_dictionary_round_trip(author):
    notebook = Notebook(title="Authorship", author=author)

    document = json.loads(json.dumps(notebook.to_dict()))
    restored = Notebook.from_dict(document)

    assert restored.author == author
    assert restored.metadata.get("author", "") == author


@pytest.mark.parametrize("author", ["Ada Lovelace", "Nguy\u1ec5n An", ""])
def test_author_survives_save_and_load(author, tmp_path):
    notebook = Notebook(title="Authorship", author=author)
    path = tmp_path / "authorship.ltlnb"

    notebook.save(path)
    restored = Notebook.load(path)

    assert restored.author == author
    assert restored.metadata.get("author", "") == author


def test_legacy_document_restores_author_from_metadata():
    document = {
        "nbformat": "1.0",
        "metadata": {"title": "Legacy notebook", "author": "Grace Hopper"},
        "cells": [],
    }

    restored = Notebook.from_dict(document)

    assert restored.author == "Grace Hopper"
    assert restored.metadata["author"] == "Grace Hopper"


def test_document_without_author_preserves_empty_default():
    document = {
        "format_version": NOTEBOOK_FORMAT_VERSION,
        "title": "Anonymous notebook",
        "cells": [],
    }

    restored = Notebook.from_dict(document)

    assert restored.author == ""
    assert "author" not in restored.metadata
