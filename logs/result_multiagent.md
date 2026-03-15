# 多 Agent Python 测试用例生成结果统计

| 文件 | 状态 | 迭代次数 | 耗时(s) | 收集 | 测试 | 行覆盖率 | 函数覆盖率 | 停止原因 |
|------|------|---------|---------|------|------|---------|-----------|----------|
| src/flask/sansio/app.py | 达到最大迭代次数 | 3 | 1179.9 | pending | pending | N/A | N/A | 已完成 3 轮，达到 max_iterations=3 |
| src/flask/sansio/blueprints.py | 达到最大迭代次数 | 3 | 908.6 | pending | pending | N/A | N/A | 已完成 3 轮，达到 max_iterations=3 |
| src/flask/sansio/scaffold.py | 达到最大迭代次数 | 3 | 924.0 | pending | pending | N/A | N/A | 已完成 3 轮，达到 max_iterations=3 |
| src/flask/json/__init__.py | 语法/导入错误 | 1 | 392.9 | failed | skipped | N/A | N/A | build_error_summary: form linux -- Python 3.11.13, pytest-9.0.2, pluggy-1.6.0 -- /usr/bin/python3
cachedir: .pytest_cache
rootdir: /flask
configfile: pyproject.toml
plugins: cov-7.0.0, anyio-4.12.1
collecting ... collected 0 items / 1 error

==================================== ERRORS ====================================
_____ ERROR collecting sstest_tests/test_src_flask_json___init___SSTest.py _____
/usr/local/lib/python3.11/site-packages/_pytest/python.py:507: in importtestmodule
    mod = import_path(
/usr/local/lib/python3.11/site-packages/_pytest/pathlib.py:587: in import_path
    importlib.import_module(module_name)
/usr/lib64/python3.11/importlib/__init__.py:126: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<frozen importlib._bootstrap>:1204: in _gcd_import
    ???
<frozen importlib._bootstrap>:1176: in _find_and_load
    ???
<frozen importlib._bootstrap>:1147: in _find_and_load_unlocked
    ???
<frozen importlib._bootstrap>:690: in _load_unlocked
    ???
/usr/local/lib/python3.11/site-packages/_pytest/assertion/rewrite.py:188: in exec_module
    source_stat, co = _rewrite_test(fn, self.config)
                      ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
/usr/local/lib/python3.11/site-packages/_pytest/assertion/rewrite.py:357: in _rewrite_test
    tree = ast.parse(source, filename=strfn)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
/usr/lib64/python3.11/ast.py:50: in parse
    return compile(source, filename, mode, flags,
E     File "/flask/sstest_tests/test_src_flask_json___init___SSTest.py", line 9
E       def test_dumps_normal_case_with_current_app():
E   IndentationError: unexpected indent
=========================== short test summary info ============================
ERROR sstest_tests/test_src_flask_json___init___SSTest.py
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
=============================== 1 error in 0.29s ===============================
 |
| src/flask/json/provider.py | 成功 | 1 | 233.4 | success | success | 100.0% | 75.0% | 行覆盖率 100.0% 已达到阈值 80.0%，Python 端强制停止迭代 |
| src/flask/json/tag.py | 成功 | 2 | 984.0 | success | success | 87.5% | 61.3% | 行覆盖率 87.5% 已达到阈值 80.0%，Python 端强制停止迭代 |
| src/flask/app.py | 语法/导入错误 | 1 | 553.1 | failed | skipped | N/A | N/A | build_error_summary: return cls(app, request=request)
           ^^^^^^^^^^^^^^^^^^^^^^^^^
src/flask/ctx.py:326: in __init__
    self.url_adapter = app.create_url_adapter(self._request)
                       ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
src/flask/app.py:534: in create_url_adapter
    request.host = get_host(request.environ, request.trusted_hosts)  # pyright: ignore
                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
/usr/local/lib/python3.11/site-packages/werkzeug/wsgi.py:107: in get_host
    environ["wsgi.url_scheme"],
    ^^^^^^^^^^^^^^^^^^^^^^^^^^
E   KeyError: 'wsgi.url_scheme'
=========================== short test summary info ============================
FAILED sstest_tests/test_src_flask_app_SSTest.py::test_create_url_adapter_with_request
FAILED sstest_tests/test_src_flask_app_SSTest.py::test_raise_routing_exception_debug
FAILED sstest_tests/test_src_flask_app_SSTest.py::test_update_template_context_defaults
FAILED sstest_tests/test_src_flask_app_SSTest.py::test_update_template_context_request
FAILED sstest_tests/test_src_flask_app_SSTest.py::test_handle_exception_no_propagate
FAILED sstest_tests/test_src_flask_app_SSTest.py::test_full_dispatch_request
FAILED sstest_tests/test_src_flask_app_SSTest.py::test_make_default_options_response
FAILED sstest_tests/test_src_flask_app_SSTest.py::test_async_to_sync - Module...
FAILED sstest_tests/test_src_flask_app_SSTest.py::test_async_to_sync_no_asgiref
FAILED sstest_tests/test_src_flask_app_SSTest.py::test_url_for_build_error - ...
FAILED sstest_tests/test_src_flask_app_SSTest.py::test_process_response_no_handlers
FAILED sstest_tests/test_src_flask_app_SSTest.py::test_process_response_with_handlers
FAILED sstest_tests/test_src_flask_app_SSTest.py::test_request_context - KeyE...
FAILED sstest_tests/test_src_flask_app_SSTest.py::test_test_request_context
FAILED sstest_tests/test_src_flask_app_SSTest.py::test_wsgi_app - KeyError: '...
======================== 15 failed, 47 passed in 0.93s =========================
 |
| src/flask/blueprints.py | 成功 | 1 | 392.7 | success | partial | 100.0% | 100.0% | 行覆盖率 100.0% 已达到阈值 80.0%，Python 端强制停止迭代 |
| src/flask/config.py | 成功 | 1 | 275.2 | success | partial | 77.3% | 100.0% | agent1_hints 为空，覆盖率目标达成或无可改进空间 |
| src/flask/ctx.py | 成功 | 1 | 550.6 | success | partial | 85.0% | 93.8% | 行覆盖率 85.0% 已达到阈值 80.0%，Python 端强制停止迭代 |
| src/flask/globals.py | 成功 | 1 | 165.0 | success | success | 100.0% | 100.0% | 行覆盖率 100.0% 已达到阈值 80.0%，Python 端强制停止迭代 |
| src/flask/wrappers.py | 成功 | 1 | 220.2 | success | success | 81.7% | 90.9% | 行覆盖率 81.7% 已达到阈值 80.0%，Python 端强制停止迭代 |
| src/flask/helpers.py | 达到最大迭代次数 | 3 | 1481.9 | pending | pending | N/A | N/A | 已完成 3 轮，达到 max_iterations=3 |
| src/flask/debughelpers.py | 成功 | 1 | 256.2 | success | partial | 67.5% | 100.0% | agent1_hints 为空，覆盖率目标达成或无可改进空间 |
| src/flask/sessions.py | 成功 | 1 | 601.9 | success | partial | 91.6% | 89.5% | 行覆盖率 91.6% 已达到阈值 80.0%，Python 端强制停止迭代 |
| src/flask/templating.py | 达到最大迭代次数 | 3 | 1145.8 | pending | pending | N/A | N/A | 已完成 3 轮，达到 max_iterations=3 |
| src/flask/testing.py | 成功 | 1 | 285.4 | success | partial | 68.8% | 100.0% | agent1_hints 为空，覆盖率目标达成或无可改进空间 |
| src/flask/cli.py | 语法/导入错误 | 2 | 1182.9 | failed | skipped | N/A | N/A | build_error_summary: dict__)
examples/tutorial/tests/conftest.py:6: in <module>
    from flaskr import create_app
E   ModuleNotFoundError: No module named 'flaskr'
_____ ERROR collecting sstest_tests/test_src_flask_json___init___SSTest.py _____
/usr/local/lib/python3.11/site-packages/_pytest/python.py:507: in importtestmodule
    mod = import_path(
/usr/local/lib/python3.11/site-packages/_pytest/pathlib.py:587: in import_path
    importlib.import_module(module_name)
/usr/lib64/python3.11/importlib/__init__.py:126: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<frozen importlib._bootstrap>:1204: in _gcd_import
    ???
<frozen importlib._bootstrap>:1176: in _find_and_load
    ???
<frozen importlib._bootstrap>:1147: in _find_and_load_unlocked
    ???
<frozen importlib._bootstrap>:690: in _load_unlocked
    ???
/usr/local/lib/python3.11/site-packages/_pytest/assertion/rewrite.py:188: in exec_module
    source_stat, co = _rewrite_test(fn, self.config)
                      ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
/usr/local/lib/python3.11/site-packages/_pytest/assertion/rewrite.py:357: in _rewrite_test
    tree = ast.parse(source, filename=strfn)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
/usr/lib64/python3.11/ast.py:50: in parse
    return compile(source, filename, mode, flags,
E     File "/flask/sstest_tests/test_src_flask_json___init___SSTest.py", line 9
E       def test_dumps_normal_case_with_current_app():
E   IndentationError: unexpected indent
=========================== short test summary info ============================
ERROR examples/javascript/tests - ModuleNotFoundError: No module named 'js_ex...
ERROR examples/tutorial/tests - ModuleNotFoundError: No module named 'flaskr'
ERROR sstest_tests/test_src_flask_json___init___SSTest.py
!!!!!!!!!!!!!!!!!!! Interrupted: 3 errors during collection !!!!!!!!!!!!!!!!!!!!
============================== 3 errors in 0.60s ===============================
 |
| src/flask/signals.py | 成功 | 1 | 185.9 | success | success | 100.0% | 100.0% | 行覆盖率 100.0% 已达到阈值 80.0%，Python 端强制停止迭代 |
| src/flask/logging.py | 成功 | 1 | 198.4 | success | partial | 85.7% | 100.0% | 行覆盖率 85.7% 已达到阈值 80.0%，Python 端强制停止迭代 |
| src/flask/views.py | 成功 | 1 | 187.8 | success | partial | 87.7% | 40.0% | 行覆盖率 87.7% 已达到阈值 80.0%，Python 端强制停止迭代 |
| src/flask/typing.py | 成功 | 1 | 136.6 | success | success | N/A | N/A | agent1_hints 为空，覆盖率目标达成或无可改进空间 |

## 统计信息

- 总处理文件数: 22
- 成功: 14
- 失败/超时/异常: 8
- 总执行时间: 12442.6s
- 平均执行时间: 565.6s
