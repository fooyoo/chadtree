from typing import Optional, Sequence, Union

from pynvim_pp.nvim import Nvim
from std2 import anext
from std2.types import Void, VoidType

from ..registry import rpc
from ..settings.localization import LANG
from ..settings.types import Settings
from ..state.next import forward
from ..state.types import Selection, State
from ..version_ctl.types import VCStatus
from ..view.types import Sortby, ViewOptions
from .shared.index import indices
from .types import Stage


@rpc(blocking=False)
async def _toggle_hidden(state: State, is_visual: bool) -> Optional[Stage]:
    """
    Toggle hidden
    """

    node = await anext(indices(state, is_visual=is_visual))
    if not node:
        return None
    else:
        focus = node.path
        show_hidden = not state.show_hidden
        selection: Selection = state.selection if show_hidden else frozenset()
        new_state = await forward(state, show_hidden=show_hidden, selection=selection)
        return Stage(new_state, focus=focus)


@rpc(blocking=False)
async def _toggle_follow(state: State, is_visual: bool) -> Stage:
    """
    Toggle follow
    """

    new_state = await forward(state, follow=not state.follow)
    await Nvim.write(LANG("follow_mode_indi", follow=str(new_state.follow)))
    return Stage(new_state)


@rpc(blocking=False)
async def _toggle_follow_links(state: State, is_visual: bool) -> Stage:
    """
    Toggle --follow
    """

    follow_links = not state.follow_links
    new_state = await forward(state, follow_links=follow_links)
    await Nvim.write(LANG("follow_links_indi", follow=str(new_state.follow_links)))
    return Stage(new_state)


@rpc(blocking=False)
async def _toggle_follow_ignore(state: State, is_visual: bool) -> Stage:
    """
    Toggle --follow
    """

    follow_links = not state.follow_links
    new_state = await forward(state, follow_links=follow_links)
    await Nvim.write(LANG("follow_ignore_indi", follow=str(new_state.follow_links)))
    return Stage(new_state)


@rpc(blocking=False)
async def _toggle_version_control(state: State, is_visual: bool) -> Stage:
    """
    Toggle version control
    """

    enable_vc = not state.enable_vc
    vc: Union[VoidType, VCStatus] = Void if enable_vc else VCStatus()
    new_state = await forward(state, enable_vc=enable_vc, vc=vc)
    await Nvim.write(LANG("version_control_indi", enable_vc=str(new_state.enable_vc)))
    return Stage(new_state)


# Define different sorting strategies
_SORT_STRATEGIES: Sequence[Sequence[Sortby]] = (
    # Default: folders first, then by extension, then by name
    (Sortby.is_folder, Sortby.ext, Sortby.file_name_lower, Sortby.file_name),
    # By name only (case-insensitive)
    (Sortby.file_name_lower,),
    # By name only (case-sensitive)
    (Sortby.file_name,),
    # By modification time (newest first)
    (Sortby.mtime,),
    # By modification time (oldest first)
    (Sortby.mtime_reverse,),
    # Folders first, then by name
    (Sortby.is_folder, Sortby.file_name_lower, Sortby.file_name),
)


@rpc(blocking=False)
async def _toggle_sort_by(state: State, is_visual: bool) -> Stage:
    """
    Toggle sort by strategy
    """

    # Find current strategy index
    current_sort_by = state.settings.view.sort_by
    try:
        current_index = _SORT_STRATEGIES.index(current_sort_by)
        next_index = (current_index + 1) % len(_SORT_STRATEGIES)
    except ValueError:
        # If current strategy is not in our list, start from the first one
        next_index = 0

    next_sort_by = _SORT_STRATEGIES[next_index]

    # Create new ViewOptions with updated sort_by
    current_view = state.settings.view
    new_view = ViewOptions(
        hl_context=current_view.hl_context,
        icons=current_view.icons,
        sort_by=next_sort_by,
        time_fmt=current_view.time_fmt,
        use_icons=current_view.use_icons,
    )

    # Create new Settings with updated view
    new_settings = Settings(
        close_on_open=state.settings.close_on_open,
        follow=state.settings.follow,
        follow_links=state.settings.follow_links,
        follow_ignore=state.settings.follow_ignore,
        ignores=state.settings.ignores,
        keymap=state.settings.keymap,
        lang=state.settings.lang,
        mime=state.settings.mime,
        open_left=state.settings.open_left,
        page_increment=state.settings.page_increment,
        polling_rate=state.settings.polling_rate,
        idle_timeout=state.settings.idle_timeout,
        profiling=state.settings.profiling,
        session=state.settings.session,
        show_hidden=state.settings.show_hidden,
        version_ctl=state.settings.version_ctl,
        view=new_view,
        width=state.settings.width,
        width_step=state.settings.width_step,
        win_actual_opts=state.settings.win_actual_opts,
        win_local_opts=state.settings.win_local_opts,
        min_diagnostics_severity=state.settings.min_diagnostics_severity,
        xdg=state.settings.xdg,
    )

    # Create new state with updated settings
    new_state = await forward(state, settings=new_settings)

    # Show current sorting strategy
    strategy_names = {
        (Sortby.is_folder, Sortby.ext, Sortby.file_name_lower, Sortby.file_name): "default",
        (Sortby.file_name_lower,): "name (case-insensitive)",
        (Sortby.file_name,): "name (case-sensitive)",
        (Sortby.mtime,): "mtime (newest first)",
        (Sortby.mtime_reverse,): "mtime (oldest first)",
        (Sortby.is_folder, Sortby.file_name_lower, Sortby.file_name): "folders first",
    }

    strategy_name = strategy_names.get(next_sort_by, "custom")
    await Nvim.write(LANG("sort_by_indi", strategy=strategy_name))

    return Stage(new_state)
