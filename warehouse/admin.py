from django.contrib import admin
from .models import Category, Product, Shelf, Batch, PlacementJournal


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name',)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'volume_per_unit')
    list_filter = ('category',)


@admin.register(Shelf)
class ShelfAdmin(admin.ModelAdmin):
    list_display = ('name', 'capacity_volume', 'used_volume', 'free_volume')


@admin.register(Batch)
class BatchAdmin(admin.ModelAdmin):
    list_display = ('id', 'product', 'quantity', 'received_at')


@admin.register(PlacementJournal)
class PlacementJournalAdmin(admin.ModelAdmin):
    list_display = ('event_type', 'shelf', 'batch', 'quantity', 'volume', 'timestamp')
