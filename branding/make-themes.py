#!/usr/bin/env python3
"""Write the Lyra Dark and Lyra Light themes from one palette, and check text contrast (4.5:1 or more)."""
import json, sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "overlay/extensions/theme-lyra/themes"

DARK = dict(bg="#000000", raised="#0a0a0a", hover="#141414", active="#1f1f1f", select="#2b2b2b", find="#333333",
            border="#262626", edge="#3d3d3d", fg="#e6e6e6", strong="#ffffff", muted="#a8a8a8", faint="#9c9c9c",
            accent="#ffffff", onaccent="#000000",
            red="#ff8f8f", yellow="#e8c97a", green="#9fd6a0", blue="#9ecbff", purple="#cdbcff", cyan="#8fd6cf", orange="#f0bf95",
            addbg="#9fd6a01a", delbg="#ff8f8f1f", addtext="#9fd6a01f", deltext="#ff8f8f29", stop="#2e2a12")
LIGHT = dict(bg="#ffffff", raised="#fafafa", hover="#f2f2f2", active="#e8e8e8", select="#dcdcdc", find="#d6d6d6",
             border="#dedede", edge="#bdbdbd", fg="#1f1f1f", strong="#000000", muted="#4d4d4d", faint="#595959",
             accent="#000000", onaccent="#ffffff",
             red="#a11a14", yellow="#684900", green="#185a23", blue="#0a4e94", purple="#5f36a8", cyan="#085a55", orange="#823a00",
             addbg="#1f6b2b1a", delbg="#b3261e14", addtext="#1f6b2b1f", deltext="#b3261e1f", stop="#fff3c4")


def colors(c):
    bg, fg, border, muted, strong = c["bg"], c["fg"], c["border"], c["muted"], c["strong"]
    o = {}

    def put(value, *keys):
        o.update(dict.fromkeys(keys, value))

    put(bg, "editor.background", "editorGutter.background", "editorPane.background", "editorGroupHeader.tabsBackground",
        "editorGroupHeader.noTabsBackground", "tab.activeBackground", "tab.inactiveBackground", "tab.unfocusedActiveBackground",
        "tab.unfocusedInactiveBackground", "sideBar.background", "sideBarSectionHeader.background", "sideBarTitle.background",
        "activityBar.background", "activityBarTop.background", "panel.background", "terminal.background", "titleBar.activeBackground",
        "titleBar.inactiveBackground", "statusBar.background", "statusBar.noFolderBackground", "statusBarItem.remoteBackground",
        "breadcrumb.background", "peekViewEditor.background", "editorStickyScroll.background", "notebook.editorBackground",
        "editorMarkerNavigation.background", "sideBarStickyScroll.background", "panelStickyScroll.background", "agentsPanel.background")
    put(c["raised"], "editorWidget.background", "editorHoverWidget.background", "editorSuggestWidget.background", "quickInput.background",
        "menu.background", "notifications.background", "notificationCenterHeader.background", "input.background", "dropdown.background",
        "dropdown.listBackground", "checkbox.background", "settings.textInputBackground", "settings.dropdownBackground",
        "settings.checkboxBackground", "settings.numberInputBackground", "debugToolBar.background", "peekViewResult.background",
        "peekViewTitle.background", "textCodeBlock.background", "textBlockQuote.background", "breadcrumbPicker.background",
        "commandCenter.background", "keybindingLabel.background", "statusBar.debuggingBackground", "banner.background")
    put(c["hover"], "list.hoverBackground", "editor.lineHighlightBackground", "toolbar.hoverBackground", "tab.hoverBackground",
        "tab.unfocusedHoverBackground", "statusBarItem.hoverBackground", "statusBarItem.remoteHoverBackground", "commandCenter.activeBackground",
        "editorStickyScrollHover.background", "button.secondaryBackground", "editorInlayHint.background")
    put(c["active"], "list.activeSelectionBackground", "list.inactiveSelectionBackground", "list.focusBackground", "menu.selectionBackground",
        "quickInputList.focusBackground", "editorSuggestWidget.selectedBackground", "statusBarItem.activeBackground",
        "statusBarItem.prominentBackground", "statusBarItem.prominentHoverBackground", "toolbar.activeBackground", "menubar.selectionBackground",
        "button.secondaryHoverBackground", "peekViewResult.selectionBackground", "inputOption.activeBackground", "actionBar.toggledBackground",
        "editor.inactiveSelectionBackground", "editor.wordHighlightBackground", "editor.selectionHighlightBackground",
        "editor.wordHighlightStrongBackground", "terminal.inactiveSelectionBackground", "chat.slashCommandBackground", "textPreformat.background")
    put(c["select"], "editor.selectionBackground", "terminal.selectionBackground", "selection.background")
    put(c["find"], "editor.findMatchBackground", "peekViewEditor.matchHighlightBackground", "peekViewResult.matchHighlightBackground")
    put(c["select"] + "cc", "editor.findMatchHighlightBackground", "terminal.findMatchHighlightBackground", "editor.hoverHighlightBackground")
    put(border, "sideBar.border", "activityBar.border", "panel.border", "editorGroup.border", "editorGroupHeader.tabsBorder", "tab.border",
        "titleBar.border", "statusBar.border", "statusBar.noFolderBorder", "statusBar.debuggingBorder", "sideBarSectionHeader.border",
        "panelSection.border", "panelSectionHeader.border", "menu.separatorBackground", "settings.headerBorder", "settings.rowHoverBackground",
        "editorStickyScroll.border", "notifications.border", "terminal.border", "textSeparator.foreground", "editorIndentGuide.background1",
        "editorRuler.foreground", "widget.border", "tree.indentGuidesStroke", "editorOverviewRuler.border", "textBlockQuote.border",
        "commandCenter.border", "menubar.selectionBorder", "dialog.border", "editorGroupHeader.border")
    put(c["edge"], "input.border", "dropdown.border", "checkbox.border", "menu.border", "editorWidget.border", "editorHoverWidget.border",
        "editorSuggestWidget.border", "pickerGroup.border", "button.secondaryBorder", "debugToolBar.border", "peekView.border",
        "editorIndentGuide.activeBackground1", "editorBracketMatch.border", "settings.textInputBorder", "settings.dropdownBorder",
        "settings.checkboxBorder", "settings.numberInputBorder", "keybindingLabel.border", "keybindingLabel.bottomBorder",
        "commandCenter.activeBorder", "notificationToast.border", "notificationCenter.border", "sash.hoverBorder", "editorWhitespace.foreground")
    put(c["accent"], "editor.findMatchBorder", "terminal.findMatchBorder")
    put("#00000000", "widget.shadow", "scrollbar.shadow", "editor.lineHighlightBorder", "button.border", "tab.activeBorder")
    put(fg, "foreground", "editor.foreground", "sideBar.foreground", "sideBarSectionHeader.foreground", "input.foreground", "dropdown.foreground",
        "checkbox.foreground", "menu.foreground", "menubar.selectionForeground", "quickInput.foreground", "editorWidget.foreground",
        "editorHoverWidget.foreground", "editorSuggestWidget.foreground", "notifications.foreground", "notificationCenterHeader.foreground",
        "list.hoverForeground", "terminal.foreground", "settings.textInputForeground", "settings.dropdownForeground", "settings.checkboxForeground",
        "settings.numberInputForeground", "button.secondaryForeground", "icon.foreground", "breadcrumb.focusForeground", "textPreformat.foreground",
        "keybindingLabel.foreground", "peekViewResult.fileForeground", "peekViewResult.lineForeground", "statusBarItem.hoverForeground",
        "statusBarItem.remoteHoverForeground", "statusBarItem.prominentForeground", "statusBarItem.prominentHoverForeground",
        "statusBar.debuggingForeground", "banner.foreground", "titleBar.activeForeground", "commandCenter.foreground")
    put(muted, "descriptionForeground", "tab.inactiveForeground", "tab.unfocusedActiveForeground", "tab.unfocusedInactiveForeground",
        "activityBar.inactiveForeground", "activityBarTop.inactiveForeground", "panelTitle.inactiveForeground", "statusBar.foreground",
        "statusBar.noFolderForeground", "statusBarItem.remoteForeground", "breadcrumb.foreground", "titleBar.inactiveForeground",
        "sideBarTitle.foreground", "peekViewTitleDescription.foreground", "editorInlayHint.foreground", "list.deemphasizedForeground",
        "commandCenter.inactiveForeground", "editorCodeLens.foreground", "editorSuggestWidgetStatus.foreground")
    put(c["faint"], "editorLineNumber.foreground", "input.placeholderForeground", "disabledForeground", "gitDecoration.ignoredResourceForeground",
        "editorGhostText.foreground")
    put(strong, "editorCursor.foreground", "terminalCursor.foreground", "editorLineNumber.activeForeground", "tab.activeForeground",
        "activityBar.foreground", "activityBarTop.foreground", "panelTitle.activeForeground", "list.activeSelectionForeground",
        "list.inactiveSelectionForeground", "list.focusForeground", "list.highlightForeground", "list.focusHighlightForeground",
        "quickInputList.focusForeground", "editorSuggestWidget.selectedForeground", "editorSuggestWidget.highlightForeground",
        "editorSuggestWidget.focusHighlightForeground", "menu.selectionForeground", "breadcrumb.activeSelectionForeground",
        "settings.headerForeground", "inputOption.activeForeground", "pickerGroup.foreground", "peekViewTitleLabel.foreground",
        "peekViewResult.selectionForeground", "commandCenter.activeForeground", "notificationLink.foreground", "statusBarItem.activeForeground")
    put(c["accent"], "focusBorder", "activityBar.activeBorder", "activityBarTop.activeBorder", "tab.activeBorderTop", "panelTitle.activeBorder",
        "button.background", "badge.background", "activityBarBadge.background", "progressBar.background", "inputOption.activeBorder",
        "settings.modifiedItemIndicator", "extensionButton.prominentBackground", "extensionButton.background", "textLink.foreground",
        "textLink.activeForeground", "editorLink.activeForeground", "sash.hoverBorder", "checkbox.selectBorder", "panelTitleBadge.background")
    put(c["onaccent"], "button.foreground", "badge.foreground", "activityBarBadge.foreground", "extensionButton.prominentForeground",
        "extensionButton.foreground", "panelTitleBadge.foreground", "editorCursor.background")
    put(c["muted"], "tab.unfocusedActiveBorderTop")
    put("#cfcfcf" if bg == "#000000" else "#333333", "button.hoverBackground", "extensionButton.prominentHoverBackground", "extensionButton.hoverBackground")
    put(muted + "40", "scrollbarSlider.background")
    put(muted + "66", "scrollbarSlider.hoverBackground")
    put(muted + "80", "scrollbarSlider.activeBackground")
    put(c["red"], "errorForeground", "editorError.foreground", "list.errorForeground", "gitDecoration.deletedResourceForeground",
        "gitDecoration.stageDeletedResourceForeground", "editorGutter.deletedBackground", "notificationsErrorIcon.foreground",
        "problemsErrorIcon.foreground", "debugIcon.breakpointForeground", "debugIcon.stopForeground", "inputValidation.errorBorder",
        "statusBarItem.errorForeground", "editorOverviewRuler.errorForeground", "testing.iconFailed", "minimapGutter.deletedBackground",
        "editorOverviewRuler.deletedForeground", "gitDecoration.conflictingResourceForeground", "terminalCommandDecoration.errorBackground")
    put(c["yellow"], "editorWarning.foreground", "list.warningForeground", "gitDecoration.modifiedResourceForeground",
        "gitDecoration.stageModifiedResourceForeground", "editorGutter.modifiedBackground", "notificationsWarningIcon.foreground",
        "problemsWarningIcon.foreground", "inputValidation.warningBorder", "statusBarItem.warningForeground", "editorLightBulb.foreground",
        "editorOverviewRuler.warningForeground", "editorOverviewRuler.modifiedForeground", "debugIcon.breakpointCurrentStackframeForeground")
    put(c["green"], "gitDecoration.addedResourceForeground", "gitDecoration.untrackedResourceForeground", "editorGutter.addedBackground",
        "editorOverviewRuler.addedForeground", "debugIcon.startForeground", "testing.iconPassed", "debugIcon.restartForeground",
        "gitDecoration.renamedResourceForeground", "terminalCommandDecoration.successBackground")
    put(c["blue"], "editorInfo.foreground", "notificationsInfoIcon.foreground", "problemsInfoIcon.foreground", "inputValidation.infoBorder",
        "gitDecoration.submoduleResourceForeground", "debugIcon.continueForeground", "debugIcon.stepOverForeground", "debugIcon.stepIntoForeground",
        "debugIcon.stepOutForeground", "debugIcon.pauseForeground", "editorOverviewRuler.infoForeground")
    put(c["raised"], "inputValidation.errorBackground", "inputValidation.warningBackground", "inputValidation.infoBackground",
        "statusBarItem.errorBackground", "statusBarItem.warningBackground")
    put(c["addbg"], "diffEditor.insertedLineBackground")
    put(c["delbg"], "diffEditor.removedLineBackground")
    put(c["addtext"], "diffEditor.insertedTextBackground")
    put(c["deltext"], "diffEditor.removedTextBackground")
    put(c["stop"], "editor.stackFrameHighlightBackground", "editor.focusedStackFrameHighlightBackground")
    for i, n in enumerate(("yellow", "purple", "blue"), 1):
        o[f"editorBracketHighlight.foreground{i}"] = c[n]
    for n, v in dict(Black=c["faint"], Red=c["red"], Green=c["green"], Yellow=c["yellow"], Blue=c["blue"], Magenta=c["purple"],
                     Cyan=c["cyan"], White=fg).items():
        o[f"terminal.ansi{n}"] = v
        o[f"terminal.ansiBright{n}"] = {"Black": muted, "White": strong}.get(n, v)
    return dict(sorted(o.items()))


def tokens(c):
    def rule(scopes, color=None, style=None):
        s = {k: v for k, v in (("foreground", color), ("fontStyle", style)) if v is not None}
        return {"scope": scopes, "settings": s}
    return [
        rule(["comment", "punctuation.definition.comment"], c["faint"]),
        rule(["string", "constant.other.symbol", "markup.inline.raw", "string.regexp"], c["green"]),
        rule(["constant.numeric", "constant.language", "constant.character", "support.constant", "constant.other.color",
              "keyword.other.unit"], c["orange"]),
        rule(["keyword", "storage", "storage.type", "variable.language", "keyword.operator.new", "keyword.operator.expression"], c["purple"]),
        rule(["keyword.operator", "punctuation", "meta.brace", "storage.type.function.arrow"], c["muted"]),
        rule(["entity.name.function", "support.function", "meta.function-call entity.name.function"], c["blue"]),
        rule(["entity.name.type", "entity.name.class", "entity.name.namespace", "support.type", "support.class",
              "entity.other.inherited-class"], c["cyan"]),
        rule(["entity.name.tag", "punctuation.definition.tag"], c["purple"]),
        rule(["entity.other.attribute-name", "support.type.property-name", "meta.object-literal.key"], c["blue"]),
        rule(["variable", "meta.definition.variable", "variable.other.property"], c["fg"]),
        rule(["markup.heading", "entity.name.section"], c["strong"], "bold"),
        rule(["markup.bold"], c["strong"], "bold"), rule(["markup.italic"], None, "italic"),
        rule(["markup.underline.link"], c["blue"]),
        rule(["markup.inserted"], c["green"]), rule(["markup.deleted", "invalid"], c["red"]), rule(["markup.changed"], c["yellow"]),
    ]


def rgb(h):
    return [int(h[i:i + 2], 16) for i in (1, 3, 5)]


def over(top, base):
    a = int(top[7:9], 16) / 255 if len(top) == 9 else 1
    return "#" + "".join(f"{round(t * a + b * (1 - a)):02x}" for t, b in zip(rgb(top), rgb(base)))


def contrast(a, b):
    def lum(h):
        return sum(w * (v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)
                   for w, v in zip((0.2126, 0.7152, 0.0722), (x / 255 for x in rgb(h))))
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def check(name, c, o, toks):
    """Every text color on every surface it can sit on."""
    pairs = []
    code = [c["fg"], *{t["settings"]["foreground"] for t in toks if "foreground" in t["settings"]}]
    for s in ("bg", "raised", "hover", "select", "find", "active", "stop", "addbg", "delbg", "addtext", "deltext"):
        for t in code:
            surface = over(c[s], over(c["addbg"], c["bg"]) if s == "addtext" else over(c["delbg"], c["bg"]) if s == "deltext" else c["bg"])
            pairs.append((f"code {t} on {s}", t, surface))
    for s in ("bg", "raised", "hover", "active"):
        for t in ("fg", "strong", "muted", "faint", "red", "yellow", "green", "blue"):
            pairs.append((f"{t} on {s}", c[t], c[s]))
    pairs += [("button", o["button.foreground"], o["button.background"]),
              ("button hover", o["button.foreground"], o["button.hoverBackground"]),
              ("badge", o["badge.foreground"], o["badge.background"])]
    bad = [(n, round(contrast(a, b), 2)) for n, a, b in pairs if contrast(a, b) < 4.5]
    print(f"{name}: {len(pairs)} pairs, lowest {min(contrast(a, b) for _, a, b in pairs):.2f}, below 4.5: {len(bad)}")
    return bad


def main():
    bad = []
    for name, kind, c in (("Lyra Dark", "dark", DARK), ("Lyra Light", "light", LIGHT)):
        o, t = colors(c), tokens(c)
        bad += [(name, *b) for b in check(name, c, o, t)]
        (OUT / f"lyra-{kind}.json").write_text(json.dumps(
            {"name": name, "type": kind, "semanticHighlighting": True, "colors": o, "tokenColors": t}, indent="\t") + "\n")
    for b in bad:
        print("TOO LOW", *b)
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
