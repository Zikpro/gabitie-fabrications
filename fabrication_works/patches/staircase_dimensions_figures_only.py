"""Staircase dimensions hold figures only: show the rule on each field and clean saved rows. Safe to run twice."""

from fabrication_works.dimensions import add_help, clean_saved_rows


def execute():
	add_help()
	clean_saved_rows()
