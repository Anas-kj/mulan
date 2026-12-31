"""The only place prices are worked out. Everything is integer sen."""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass

from app.models import BranchProduct, Option, OptionGroup, Product


class SelectionError(ValueError):
    """The customer's choice is not allowed. The message is safe to show."""


@dataclass(frozen=True)
class PricedItem:
    """What an order item stores: copies taken at purchase time."""

    product_name: str
    options: list[dict]
    unit_price_sen: int


def branch_price(product: Product, exception: BranchProduct | None) -> int:
    if exception is not None and exception.price_override_sen is not None:
        return exception.price_override_sen
    return product.base_price_sen


def price_item(
    product: Product,
    exception: BranchProduct | None,
    groups: Sequence[tuple[OptionGroup, Sequence[Option]]],
    selected: Sequence[uuid.UUID],
) -> PricedItem:
    """Check a selection against the product's option groups and price it.

    `groups` are the groups attached to the product with their options, in display order, loaded by the
    server. The client only ever supplies `selected` option ids. Discounts cannot take a price below zero.
    """
    if product.archived_at is not None:
        raise SelectionError(f"{product.name} is no longer available")
    if exception is not None and exception.sold_out:
        raise SelectionError(f"{product.name} is sold out")

    wanted = set(selected)
    if len(wanted) != len(selected):
        raise SelectionError("The same option was chosen twice")
    if wanted - {option.id for _, options in groups for option in options}:
        raise SelectionError(f"An option is not available for {product.name}")

    chosen_options = []
    total = branch_price(product, exception)
    for group, options in groups:
        chosen = [option for option in options if option.id in wanted]
        if len(chosen) < group.min_select:
            raise SelectionError(f"{group.name}: choose at least {group.min_select}")
        if len(chosen) > group.max_select:
            raise SelectionError(f"{group.name}: choose at most {group.max_select}")
        for option in chosen:
            total += option.price_delta_sen
            chosen_options.append(
                {"group": group.name, "option": option.name, "price_delta_sen": option.price_delta_sen}
            )
    return PricedItem(product_name=product.name, options=chosen_options, unit_price_sen=max(total, 0))
