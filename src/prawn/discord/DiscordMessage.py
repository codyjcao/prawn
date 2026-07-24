#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("DiscordMessage",)

from datetime import datetime

from discord import Attachment, Message

from prawn.protocols import Message as MessageProtocol


class DiscordMessage(MessageProtocol[str]):
    def __init__(self, message: Message):
        self.__backing_message = message

    @property
    def author(self) -> str:
        return self.__backing_message.author.display_name
    
    @property
    def content(self) -> str:
        text = self.__backing_message.content
        image_notes = [
            f"(image attached: {attachment.filename})"
            for attachment in self.__image_attachments
        ]
        return " ".join([text, *image_notes]).strip()

    @property
    def image_urls(self) -> tuple[str, ...]:
        return tuple(
            attachment.url for attachment in self.__image_attachments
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
