from app.services.chapter_splitter import split_text_into_chapters


def test_split_text_into_chapters_by_titles():
    text = """序章
风起。

第一段。

第1章 初见
她走进雨里。

他说你好。

第2章 同行
他们继续向前。"""
    chapters = split_text_into_chapters(text)

    assert len(chapters) == 3
    assert chapters[0].title == "序章"
    assert chapters[0].needs_review is False
    assert chapters[1].title == "第1章 初见"
    assert chapters[2].title == "第2章 同行"


def test_split_text_into_chapters_with_preface_before_title():
    text = """作品相关
作者的话。

第1章 开始
正文内容。"""
    chapters = split_text_into_chapters(text)

    assert len(chapters) == 2
    assert chapters[0].title == "开篇"
    assert chapters[0].needs_review is True
    assert chapters[1].title == "第1章 开始"


def test_split_text_into_chapters_fallback_when_no_titles():
    text = "\n\n".join([f"第{i}段内容" * 40 for i in range(1, 6)])
    chapters = split_text_into_chapters(text, fallback_target_chars=120)

    assert len(chapters) >= 2
    assert all(chapter.needs_review for chapter in chapters)
    assert all("待校对" in chapter.title for chapter in chapters)
