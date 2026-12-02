from rest_framework.filters import OrderingFilter


class StableOrderingFilter(OrderingFilter):
    def get_ordering(self, request, queryset, view):
        ordering = super().get_ordering(request, queryset, view)
        ordering = list(ordering or ())
        pk_name = queryset.model._meta.pk.name

        if not any(field.lstrip('-') in ('pk', pk_name) for field in ordering):
            ordering.append('-pk')

        return ordering