from rest_framework.pagination import PageNumberPagination


class OfferPagination(PageNumberPagination):
    """Paginates the offer list with 6 items per page (matches frontend)."""

    page_size = 6
    page_size_query_param = "page_size"