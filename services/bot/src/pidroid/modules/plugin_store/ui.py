import calendar
from collections import defaultdict

import discord
from discord import ui, utils

from pidroid.modules.plugin_store.types import CreatorEntryDict, PluginEntry, PluginStoreStatisticsDict
from pidroid.utils import clean_inline_translations

MAX_GALLERY_ITEMS = 10
MAX_CREATORS_DISPLAYED = 10
MAX_TOP_PLUGINS_DISPLAYED = 9

def distribute_fairly(entries: list[CreatorEntryDict], limit: int = 10) -> list[int]:
    """Distributes slots fairly among entries based on their plugin counts using the Largest Remainder Method."""
    if not entries:
        return []

    counts = [int(e["plugins"]) for e in entries]
    total = sum(counts)

    # In the case of no plugins, return zero allocation for everyone
    if total == 0:
        return [0] * len(entries)

    # Initial allocation (Floor of the proportional share)
    allocated: list[int] = []
    remainders: list[float] = []
    for count in counts:
        raw_share = (count / total) * limit
        floor_val = int(raw_share)
        allocated.append(floor_val)
        remainders.append(raw_share - floor_val)

    # Distribute remaining slots
    leftover = limit - sum(allocated)
    # We sort the indices of the remainders list based on their values (descending)
    # This tells us which indices deserve the "leftover" slots first
    priority_indices = sorted(range(len(remainders)), key=lambda i: remainders[i], reverse=True)

    for i in range(leftover):
        index_to_increase = priority_indices[i]
        allocated[index_to_increase] += 1

    return allocated

class PluginEntryContainer(ui.Container["MonthlyPluginReportLayout"]):
    def __init__(self, index: int, entry: PluginEntry) -> None:
        super().__init__()
        title = f"### {index + 1}. {clean_inline_translations(entry['name'])}"
        text = ""
        text += "**👤 Author:** " + utils.escape_markdown(entry["author_name"]) + "\n"
        text += f"**📥 Downloads:** {entry['downloads']:,}\n"
        rating_percentage = round(entry["rating_sum"] / entry["rating_count"] * 100)
        text += f"**📊 Rating:** {rating_percentage}% ({entry['rating_count']:,} ratings)\n"

        url = f"https://data.theotown.com/get_file.php?t=pf&name={entry['img']}"
        _ = self.add_item(ui.Section(
            f"{title}\n{text}",
            accessory=ui.Thumbnail[MonthlyPluginReportLayout](url),
        ))

class MonthlyPluginReportLayout(ui.LayoutView):
    def __init__(self, data: PluginStoreStatisticsDict) -> None:
        super().__init__()

        plugin_count_last_month = data["plugin count last month"]
        plugin_creators_last_month = data["plugin creators last month"]
        plugin_creators_all_time = data["plugin creators all time"]
        plugin_creators_all_time_by_downloads = data["plugin creators all time by downloads"]
        plugins_all_time = data["plugins all time"]

        year_of_data = int(data["year"])
        month_of_data = int(data["month"])
        month_name = calendar.month_name[month_of_data]

        # Display creators of last month
        text = f"## Plugin Store statistics for {month_name}\n"
        text += f"In total {plugin_count_last_month} new plugins have been released in {month_name} of {year_of_data}. Major contributors were:\n"

        # Group creators by plugin count
        grouped_creators: dict[int, list[str]] = defaultdict(list)
        for entry in plugin_creators_last_month:
            escaped_name = utils.escape_markdown(entry["author_name"])
            grouped_creators[entry["plugins"]].append(escaped_name)
        for count, names in sorted(grouped_creators.items(), key=lambda x: x[0], reverse=True):
            names_str = ", ".join(names)
            text += f"- {names_str} ({count} plugin(s))\n"
        _ = self.add_item(ui.TextDisplay(text))

        # Show those plugins in a gallery, allocating slots fairly based on plugin count
        distribution = distribute_fairly(plugin_creators_last_month, limit=MAX_GALLERY_ITEMS)
        gallery_items: list[discord.MediaGalleryItem] = []
        gallery_items.extend(
            discord.MediaGalleryItem(
                f"https://data.theotown.com/get_file.php?t=pf&name={plugin_creators_last_month[i]['plugin arr'][j]['img']}",
            )
            for i, slot_count in enumerate(distribution)
            for j in range(slot_count)
        )
        if gallery_items:
            _ = self.add_item(ui.MediaGallery(
                *gallery_items,
            ))

        # Display most popular creators of all time by plugin count and by downloads
        most_popular_creators = "## Most Prolific Creators\n"
        for i, entry in enumerate(plugin_creators_all_time[:MAX_CREATORS_DISPLAYED]):
            name = entry["author_name"]
            if i == 0:
                name += " 🏆"
            most_popular_creators += f"{i+1}. {name}\n {entry['plugins']:,} plugin(s) | {entry['downloads']:,} downloads\n"
        _ = self.add_item(ui.TextDisplay(most_popular_creators))

        most_popular_creators_by_downloads = "## Most Popular Creators\n"
        for i, entry in enumerate(plugin_creators_all_time_by_downloads[:MAX_CREATORS_DISPLAYED]):
            name = entry["author_name"]
            if i == 0:
                name += " 🏆"
            most_popular_creators_by_downloads += f"{i+1}. {name}\n {entry['plugins']:,} plugin(s) | {entry['downloads']:,} downloads\n"
        _ = self.add_item(ui.TextDisplay(most_popular_creators_by_downloads + "## Current Community Favourites"))

        # Display top plugins of all time
        plugins_all_time = data["plugins all time"]
        for i, top_plugin in enumerate(plugins_all_time[:MAX_TOP_PLUGINS_DISPLAYED]):
            _ = self.add_item(PluginEntryContainer(i, top_plugin))
