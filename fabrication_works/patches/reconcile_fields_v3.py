"""Seed the Drawing Confirmation wording on sites that already have the app."""

from fabrication_works.setup import reconcile


def execute():
	reconcile()
