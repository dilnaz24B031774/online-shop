"""Sizes and gender for clothes and shoes. Used by the data migration and by load_catalog."""

CLOTHES_WOMEN = ["XS", "S", "M", "L", "XL"]
CLOTHES_MEN = ["S", "M", "L", "XL", "XXL"]
SHOES_WOMEN = ["35", "36", "37", "38", "39", "40"]
SHOES_MEN = ["40", "41", "42", "43", "44", "45"]

# sku -> who the product is for
GENDER = {
    # clothes
    "FA-SUMDR": "women", "FA-TARTN": "women", "FA-GOWN": "women", "FA-DRPEA": "women",
    "FA-BLUFR": "women", "FA-GRAYD": "women", "FA-CORST": "women", "FA-MARNI": "women",
    "FA-CHKSH": "men", "FA-PLAID": "men", "FA-AORUS": "men", "FA-SHORT": "men", "FA-MCHCK": "men",
    # shoes
    "SH-CKHEL": "women", "SH-GOLD": "women", "SH-RED": "women", "SH-SLIPR": "women", "SH-PAMPI": "women",
    "SH-AJ1": "men", "SH-PUMA": "men", "SH-OFFWR": "men", "SH-CLEAT": "men",
}


def sizes_for(sku: str) -> list[str]:
    gender = GENDER.get(sku)
    if not gender:
        return []
    if sku.startswith("SH-"):
        return SHOES_WOMEN if gender == "women" else SHOES_MEN
    return CLOTHES_WOMEN if gender == "women" else CLOTHES_MEN


def apply_sizes(Product, ProductSize) -> int:
    """Sets gender and adds missing sizes. Safe to run many times. Returns the number of new size rows."""
    added = 0
    for product in Product.objects.filter(sku__in=GENDER.keys()):
        if product.gender != GENDER[product.sku]:
            product.gender = GENDER[product.sku]
            product.save(update_fields=["gender"])
        have = set(ProductSize.objects.filter(product=product).values_list("label", flat=True))
        for position, label in enumerate(sizes_for(product.sku)):
            if label not in have:
                ProductSize.objects.create(product=product, label=label, position=position)
                added += 1
    return added
