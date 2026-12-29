from collections import OrderedDict

from rest_framework.pagination import LimitOffsetPagination
from rest_framework.response import Response


class HabitPagination(LimitOffsetPagination):
    """Пагинация с выводом limit/offset/count/results (по заданию — 5 на страницу)."""
    default_limit = 5

    def get_paginated_response(self, data):
        return Response(OrderedDict([
            ("count", self.count),
            ("limit", self.limit),
            ("offset", self.offset),
            ("next", self.get_next_link()),
            ("previous", self.get_previous_link()),
            ("results", data),
        ]))
