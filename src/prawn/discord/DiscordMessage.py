#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("DiscordMessage",)

from datetime import datetime

from discord import Message

from prawn.protocols import Message as MessageProtocol


class DiscordMessage(MessageProtocol[str]):
    def __init__(self, message: Message):
        self.__backing_message = message

    @property
    def author(self) -> str:
        return self.__backing_message.author.display_name
    
    @property
    def content(self) -> str:
        return self.__backing_message.content
    
    @property
    def timestamp(self) -> datetime:
        return self.__backing_message.created_at 

