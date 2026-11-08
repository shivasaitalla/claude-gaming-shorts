#!/usr/bin/env python3
"""gallery-dl wrapper: Instagram hashtag pages from the tab in $IG_TAG_TAB ("top" | "clips" | "recent").
Stock gallery-dl hardcodes "recent" (only minutes-old posts). Same CLI args as gallery-dl."""
import os, sys
from gallery_dl import main
from gallery_dl.extractor import instagram

TAB = os.environ.get('IG_TAG_TAB', 'top')

def tags_sections(self, tag):
    return self._pagination_sections(f'/v1/tags/{tag}/sections/', {
        'include_persistent': '0', 'max_id': None, 'page': None, 'surface': 'grid', 'tab': TAB})

def tags_media(self, tag):   # top/clips sections nest media differently (grids, one_by_two clips) -> walk them
    def walk(o):
        if isinstance(o, dict):
            if isinstance(o.get('media'), dict) and 'code' in o['media']:
                yield o['media']
            else:
                for v in o.values(): yield from walk(v)
        elif isinstance(o, list):
            for v in o: yield from walk(v)
    for s in self.tags_sections(tag):
        yield from walk(s.get('layout_content', s))

instagram.InstagramAPI.tags_sections = tags_sections
instagram.InstagramAPI.tags_media = tags_media
sys.exit(main())
