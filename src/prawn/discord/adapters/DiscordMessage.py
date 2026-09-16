#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("DiscordMessage",)

from datetime import datetime
from typing import NamedTuple

from discord import Attachment, Message as DiscordAPIMessage

from prawn.protocols import MessageProtocol


class Content(NamedTuple):
    text: str
    image_urls: tuple[str, ...] = ()


class DiscordMessage(MessageProtocol[Content]):
    def __init__(self, message: DiscordAPIMessage):
        self.__backing_message = message

    @property
    def author(self) -> str:
        return self.__backing_message.author.display_name

    @property
    def content(self) -> Content:
        text = self.__backing_message.content
        image_notes = [
            f"(image attached: {attachment.filename})"
            for attachment in self.__image_attachments
        ]
        return Content(
            text=" ".join([text, *image_notes]).strip(),
            image_urls=tuple(
                attachment.url for attachment in self.__image_attachments
            ),
        )

    @property
    def __image_attachments(self) -> list[Attachment]:
        return [
            attachment
            for attachment in self.__backing_message.attachments
            if attachment.content_type
            and attachment.content_type.startswith("image/")
        ]

    @property
    def timestamp(self) -> datetime:
        return self.__backing_message.created_at
