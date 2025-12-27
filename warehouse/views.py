from django.shortcuts import render, redirect
from django.urls import reverse
from django.contrib import messages

from .forms import AllocationForm
from .models import Product, Shelf, Batch, suggest_shelves_for_product
from .models import allocate_for_issue, PlacementJournal


def index(request):
    form = AllocationForm()
    shelves = Shelf.objects.all()
    q = request.GET.get('q')
    search_results = None
    if q:
        search_results = Product.objects.filter(name__icontains=q)
    return render(request, 'warehouse/index.html', {'form': form, 'shelves': shelves, 'search_results': search_results})


def propose(request):
    if request.method == 'POST':
        form = AllocationForm(request.POST)
        if form.is_valid():
            product = form.cleaned_data['product']
            quantity = form.cleaned_data['quantity']
            allocations, remaining = suggest_shelves_for_product(product, quantity)
            return render(request, 'warehouse/propose.html', {
                'product': product,
                'quantity': quantity,
                'allocations': allocations,
                'remaining': remaining,
            })
    return redirect('warehouse:index')


def receive_batch(request):
    if request.method == 'POST':
        product_id = request.POST.get('product_id')
        quantity = int(request.POST.get('quantity', 0))
        product = Product.objects.get(id=product_id)
        allocations, remaining = suggest_shelves_for_product(product, quantity)
        if remaining > 0:
            messages.error(request, 'Not enough free space to store whole batch.')
            return redirect('warehouse:index')

        batch = Batch.objects.create(product=product, quantity=quantity)
        for alloc in allocations:
            shelf = alloc['shelf']
            units = alloc['units']
            vol = alloc['volume']
            from .models import PlacementJournal
            PlacementJournal.objects.create(event_type=PlacementJournal.IN, shelf=shelf, batch=batch, quantity=units, volume=vol)

        messages.success(request, 'Batch received and placed.')
        return redirect('warehouse:index')
    return redirect('warehouse:index')


def search(request):
    q = request.GET.get('q', '')
    results = Product.objects.filter(name__icontains=q) if q else None
    return render(request, 'warehouse/search.html', {'query': q, 'results': results})


def issue(request):
    if request.method == 'POST':
        product_id = request.POST.get('product_id')
        quantity = int(request.POST.get('quantity', 0))
        product = Product.objects.get(id=product_id)
        allocations, remaining = allocate_for_issue(product, quantity)
        if remaining > 0:
            messages.error(request, 'Недостаточно товара на складе для выдачи')
            return redirect('warehouse:index')
        for a in allocations:
            PlacementJournal.objects.create(event_type=PlacementJournal.OUT, shelf=a['shelf'], batch=a['batch'], quantity=a['units'], volume=a['volume'])
        messages.success(request, 'Товар выдан и места освобождены')
        return redirect('warehouse:index')
    return redirect('warehouse:index')


def journal(request):
    entries = PlacementJournal.objects.order_by('-timestamp')[:200]
    return render(request, 'warehouse/journal.html', {'entries': entries})
