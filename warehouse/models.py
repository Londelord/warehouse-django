from django.db import models
from django.utils import timezone
from decimal import Decimal, ROUND_DOWN


class Category(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name


class Product(models.Model):
    name = models.CharField(max_length=200)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)
    volume_per_unit = models.DecimalField(max_digits=10, decimal_places=3)

    def __str__(self):
        return self.name


class Shelf(models.Model):
    name = models.CharField(max_length=50)
    capacity_volume = models.DecimalField(max_digits=12, decimal_places=3)
    used_volume = models.DecimalField(max_digits=12, decimal_places=3, default=Decimal('0'))

    def __str__(self):
        return f"{self.name} ({self.free_volume} free)"

    @property
    def free_volume(self):
        return max(self.capacity_volume - self.used_volume, Decimal('0'))

    def allocate_volume(self, volume):
        self.used_volume = (self.used_volume + Decimal(volume)).quantize(Decimal('0.001'))
        self.save()

    def release_volume(self, volume):
        self.used_volume = max(self.used_volume - Decimal(volume), Decimal('0'))
        self.save()


class Batch(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField()
    received_at = models.DateTimeField(default=timezone.now)

    @property
    def total_volume(self):
        return (self.product.volume_per_unit * Decimal(self.quantity)).quantize(Decimal('0.001'))

    def __str__(self):
        return f"Batch {self.id} - {self.product.name} x{self.quantity}"


class PlacementJournal(models.Model):
    IN = 'IN'
    OUT = 'OUT'
    TYPE_CHOICES = [(IN, 'In'), (OUT, 'Out')]

    event_type = models.CharField(max_length=3, choices=TYPE_CHOICES)
    shelf = models.ForeignKey(Shelf, on_delete=models.CASCADE)
    batch = models.ForeignKey(Batch, on_delete=models.SET_NULL, null=True, blank=True)
    quantity = models.PositiveIntegerField()
    volume = models.DecimalField(max_digits=12, decimal_places=3)
    timestamp = models.DateTimeField(default=timezone.now)

    def save(self, *args, **kwargs):
        creating = self._state.adding
        super().save(*args, **kwargs)
        if creating:
            if self.event_type == self.IN:
                self.shelf.allocate_volume(self.volume)
            else:
                self.shelf.release_volume(self.volume)

    def __str__(self):
        return f"{self.event_type} {self.quantity} on {self.shelf.name} ({self.volume})"


def suggest_shelves_for_product(product: Product, quantity: int):
    from decimal import Decimal

    needed_units = int(quantity)
    unit_vol = Decimal(product.volume_per_unit)
    shelves = list(Shelf.objects.all())
    shelves.sort(key=lambda s: s.free_volume, reverse=True)

    allocations = []
    for sh in shelves:
        if needed_units <= 0:
            break
        max_units = int((sh.free_volume // unit_vol))
        if max_units <= 0:
            continue
        take = min(needed_units, max_units)
        vol = (unit_vol * take).quantize(Decimal('0.001'))
        allocations.append({'shelf': sh, 'units': take, 'volume': vol})
        needed_units -= take

    return allocations, needed_units


def available_placements_for_product(product: Product):
    from django.db.models import Sum

    in_entries = PlacementJournal.objects.filter(event_type=PlacementJournal.IN, batch__product=product)
    results = []
    for ent in in_entries:
        out_sum = PlacementJournal.objects.filter(event_type=PlacementJournal.OUT, shelf=ent.shelf, batch=ent.batch).aggregate(total=Sum('quantity'))['total'] or 0
        available_units = ent.quantity - int(out_sum)
        if available_units > 0:
            results.append({'journal': ent, 'shelf': ent.shelf, 'batch': ent.batch, 'units': available_units, 'unit_vol': (product.volume_per_unit)})
    results.sort(key=lambda r: r['units'], reverse=True)
    return results


def allocate_for_issue(product: Product, quantity: int):
    from decimal import Decimal

    need = int(quantity)
    unit_vol = Decimal(product.volume_per_unit)
    placements = available_placements_for_product(product)
    allocs = []
    for p in placements:
        if need <= 0:
            break
        take = min(need, p['units'])
        vol = (unit_vol * take).quantize(Decimal('0.001'))
        allocs.append({'shelf': p['shelf'], 'batch': p['batch'], 'units': take, 'volume': vol})
        need -= take
    return allocs, need
