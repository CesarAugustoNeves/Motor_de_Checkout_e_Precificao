import checkout


def test_package_is_importable() -> None:
    assert checkout.__doc__ is not None
