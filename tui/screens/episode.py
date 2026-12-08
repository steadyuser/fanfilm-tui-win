import sys
from textual import work
from textual.app import ComposeResult
from textual.widgets import Label, DataTable

from tui.i18n import tr, update_binding_descriptions
from tui.screens.base import BaseScreen

class EpisodeScreen(BaseScreen):
    BINDINGS = [("escape", "app.pop_screen", "Back")]

    def __init__(self, tvshow, season):
        super().__init__()
        self.tvshow = tvshow
        self.season = season

    def compose_left(self) -> ComposeResult:
        title_label = tr("episodes_season", season=self.season.season)
        if getattr(self.tvshow, 'is_anilist', False):
            title_label = tr("episodes_anime")
        yield Label(title_label, classes="title-label")
        yield DataTable(id="episode-table", cursor_type="row")

    def on_mount(self) -> None:
        super().on_mount()
        update_binding_descriptions(self, {"app.pop_screen": "bind_back"})
        self.query_one("#meta-panel").update_meta(self.tvshow)
        self.load_episodes()

    @work(thread=True)
    def load_episodes(self):
        try:
            if getattr(self.tvshow, 'is_anilist', False):
                from lib.api.anilist import get_anilist_episodes
                episodes = get_anilist_episodes(self.tvshow.anilist_id)
                self.app.call_from_thread(self.show_episodes, episodes)
                return
                
            from lib.ff.info import ffinfo
            from lib.defs import MediaRef
            season_ref = MediaRef.tvshow(self.tvshow.ffid, self.season.season)
            season_item = ffinfo.get_item(season_ref)
            episodes = list(season_item.episode_iter()) if season_item else []
            self.app.call_from_thread(self.show_episodes, episodes)
        except Exception as e:
            import traceback
            traceback.print_exc(file=sys.stderr)
            self.app.call_from_thread(self.load_failed, str(e))

    def load_failed(self, error_msg):
        self.notify(tr("load_error", error=error_msg), severity="error")

    def show_episodes(self, episodes):
        self.episodes = episodes
        table = self.query_one(DataTable)
        table.add_column(tr("col_episode"))
        all_text = tr("download_full_series") if getattr(self.tvshow, 'is_anilist', False) else tr("download_full_season")
        table.add_row(all_text, key="ALL")
        for i, e in enumerate(episodes):
            display_text = e.label if getattr(self.tvshow, 'is_anilist', False) else tr("episode_row", ep=e.episode, title=e.title)
            table.add_row(display_text, key=str(i))
        table.focus()

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        key = event.row_key.value
        from tui.screens.scraping import ScrapingScreen
        if key == "ALL":
            self.app.push_screen(ScrapingScreen(self.episodes[0], queue=self.episodes))
        else:
            self.app.push_screen(ScrapingScreen(self.episodes[int(key)]))
