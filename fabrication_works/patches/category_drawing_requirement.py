"""The Item Category gets Default Drawing Requirement (Jodie 13 Nov 2026) on sites that already have the app."""

from fabrication_works.setup import reconcile


def execute():
	reconcile()
