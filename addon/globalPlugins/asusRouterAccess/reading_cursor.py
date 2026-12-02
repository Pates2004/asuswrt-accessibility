from dataclasses import dataclass

import api
from comtypes import COMError
from controlTypes import Role, State
import mouseHandler
import textInfos


_keyboard_generation = 0
_refocus_roles = (Role.BUTTON, Role.LINK, Role.TAB, Role.TOGGLEBUTTON)
_recoverable_errors = (AttributeError, COMError, KeyError, LookupError, RuntimeError, TypeError, ValueError)


def note_gesture(gesture):
    global _keyboard_generation
    if not gesture.isModifier:
        _keyboard_generation += 1
    return True


def input_activity():
    return _keyboard_generation, mouseHandler.lastMouseEventTime


def field_identifier(field):
    return int(field["controlIdentifier_docHandle"]), int(field["controlIdentifier_ID"])


@dataclass(frozen=True)
class Anchor:
    identifier: tuple[int, int]
    relative: int
    length: int
    text_hash: int


class ReadingCursor:
    def __init__(self, buffer, standard_text_info, is_enabled, dialog_ids):
        self.buffer = buffer
        self.text_info = standard_text_info
        self.is_enabled = is_enabled
        self.dialog_ids = dialog_ids
        self.last_control = None
        self.clear()

    def clear(self):
        self.anchors = ()
        self.previous_focus = None

    def raw_range(self, start, end):
        return self.text_info(self.buffer, textInfos.offsets.Offsets(start, end))

    def observe_focus(self, obj):
        self.last_control = None
        try:
            if obj.role in _refocus_roles:
                self.last_control = self.buffer.VBufHandle, self.buffer.getIdentifierFromNVDAObject(obj)
        except _recoverable_errors:
            pass

    def capture_anchors(self, info):
        offset = info._startOffset
        fields = [part.field for part in self.raw_range(offset, offset + 1).getTextWithFields()
                  if isinstance(part, textInfos.FieldCommand) and part.command == "controlStart"]
        if any(field.get("role") == Role.EDITABLETEXT or State.PROTECTED in field.get("states", ())
               for field in fields):
            return (), False
        in_dialog = any(field.get("role") == Role.DIALOG
                        or field.get("IAccessible2::attribute_id") in self.dialog_ids for field in fields)
        anchors = []
        seen_ranges = set()
        for field in reversed(fields):
            if field.get("role") == Role.DOCUMENT:
                continue
            try:
                identifier = field_identifier(field)
                start, end = info._getOffsetsFromFieldIdentifier(*identifier)
            except _recoverable_errors:
                continue
            if (start, end) in seen_ranges or not start <= offset < end or end - start > 4096:
                continue
            seen_ranges.add((start, end))
            text = self.raw_range(start, end).text
            if text.strip():
                anchors.append(Anchor(identifier, offset - start, end - start, hash(text)))
                if len(anchors) == 3:
                    break
        return tuple(anchors), in_dialog

    def remember(self, info):
        self.clear()
        if not self.is_enabled() or not info.isCollapsed:
            return
        try:
            self.anchors, in_dialog = self.capture_anchors(info)
            if self.anchors:
                self.handle = self.buffer.VBufHandle
                self.offset = info._startOffset
                self.activity = input_activity()
                if not in_dialog:
                    focus = api.getFocusObject()
                    try:
                        if focus.treeInterceptor is self.buffer:
                            if focus.role in _refocus_roles:
                                self.previous_focus = self.buffer.getIdentifierFromNVDAObject(focus)
                            elif (focus.role == Role.DOCUMENT and self.last_control is not None
                                  and self.last_control[0] is self.handle):
                                # Gecko can return native focus to the document during browse navigation.
                                self.previous_focus = self.last_control[1]
                    except _recoverable_errors:
                        pass
        except _recoverable_errors:
            self.clear()

    def relocated_offset(self, info):
        for anchor in self.anchors:
            try:
                start, end = info._getOffsetsFromFieldIdentifier(*anchor.identifier)
                if end - start == anchor.length and hash(self.raw_range(start, end).text) == anchor.text_hash:
                    return start + anchor.relative
            except _recoverable_errors:
                continue
        return None

    def restore_after_update(self):
        if not self.anchors:
            return
        try:
            if not self.is_enabled() or self.handle is not self.buffer.VBufHandle:
                self.clear()
                return
            if api.getFocusObject().treeInterceptor is not self.buffer:
                # A DOM redraw can briefly focus browser chrome before refocusing the same control.
                if self.activity != input_activity():
                    self.clear()
                return
            current = self.text_info(self.buffer, textInfos.POSITION_SELECTION)
            target = self.relocated_offset(current) if current.isCollapsed else None
            if target is None or not min(self.offset, target) <= current._startOffset <= max(self.offset, target):
                self.clear()
                return
            if current._startOffset != target:
                self.raw_range(target, target).updateSelection()
            if target != self.offset:
                self.offset = target
                self.anchors, _ = self.capture_anchors(self.raw_range(target, target))
        except _recoverable_errors:
            self.clear()

    def ignore_refocus(self, obj):
        if self.previous_focus is None or not self.anchors or not self.is_enabled():
            return False
        try:
            if (self.handle is not self.buffer.VBufHandle or self.activity != input_activity()
                    or obj == getattr(self.buffer, "_objPendingFocusBeforeActivate", None)
                    or obj.role not in _refocus_roles
                    or self.buffer.getIdentifierFromNVDAObject(obj) != self.previous_focus):
                return False
            caret = self.text_info(self.buffer, textInfos.POSITION_SELECTION)
            focus = self.text_info(self.buffer, obj)
            return (caret.isCollapsed and self.relocated_offset(caret) == caret._startOffset
                    and not focus._startOffset <= caret._startOffset < focus._endOffset)
        except _recoverable_errors:
            return False
