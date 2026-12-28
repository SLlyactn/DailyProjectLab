"""Explain fixed synthetic attempts. main.extract remains the decision maker."""
import json
import main

MODES = ('repair', 'clean', 'stuck', 'multi', 'repeat_key', 'limit', 'boolean')
RULES = {'title': '非空白 UTF-8 文本，长度 1–60', 'priority': '严格整数 1–5，不接受布尔、浮点或数字字符串'}
TYPES = {str:'string', int:'integer', float:'float', bool:'boolean',
         list:'array', dict:'object', type(None):'null'}


def simulator(mode):
    if mode in ('repair', 'clean', 'stuck'):
        return main.mock(mode)
    samples = {
        'multi': '{"title":" ","priority":0,"extra":"demo"}',
        'repeat_key': '{"title":"Desk","priority":1,"priority":4}',
        'limit': '{"title":"Desk","priority":6}',
        'boolean': '{"title":"Desk","priority":true}'
    }

    def respond(feedback):
        if feedback is None:
            return samples[mode]
        if mode == 'multi' and feedback == 'expected exactly title and priority':
            return '{"title":"Desk","priority":0}'
        if mode == 'repeat_key':
            return samples[mode]
        return '{"title":"Desk","priority":5}'
    return respond


def issue(path, rule, actual, **extra):
    return dict(path=path, rule=rule, actual=actual, **extra)


def inspect_output(raw):
    if not isinstance(raw,str) or len(raw)>4096:
        return None, [issue('$','最多 4096 字符','输入不符合长度或类型限制')]
    duplicates = []

    def record(pairs):
        result = {}
        for key,value in pairs:
            if key in result:
                duplicates.append(key)
            result[key] = value
        return result

    try:
        obj = json.loads(raw, object_pairs_hook=record, parse_constant=main.reject)
    except json.JSONDecodeError as e:
        return None, [issue('$','合法 JSON',e.msg,line=e.lineno,column=e.colno)]
    except (ValueError,RecursionError):
        return None, [issue('$','标准 JSON','数字或嵌套无效')]
    if duplicates:
        return None, [issue('$','键必须唯一','重复键 '+k) for k in duplicates]
    if type(obj) is not dict:
        return None, [issue('$','工单对象',TYPES[type(obj)])]
    errors=[]
    for key in sorted(set(RULES)-set(obj)):
        errors.append(issue('$.'+key,RULES[key],'缺失'))
    for key in sorted(set(obj)-set(RULES)):
        errors.append(issue('$.'+key,'禁止额外字段','多余字段'))
    if 'title' in obj:
        title=obj['title']
        if type(title) is not str or not title.strip() or len(title)>60:
            errors.append(issue('$.title',RULES['title'],TYPES[type(title)]+' '+json.dumps(title)))
        else:
            try:
                title.encode('utf8')
            except UnicodeEncodeError:
                errors.append(issue('$.title',RULES['title'],'无法编码为 UTF-8'))
    if 'priority' in obj:
        p=obj['priority']
        if type(p) is not int or not 1<=p<=5:
            errors.append(issue('$.priority',RULES['priority'],TYPES[type(p)]+' '+json.dumps(p)))
    return obj,errors


def signature(obj,key):
    if key not in obj:
        return '缺失'
    value=obj[key]
    return TYPES[type(value)]+' '+json.dumps(value,ensure_ascii=False)


def changes(old,new):
    if old is None or new is None:
        return None
    return [dict(path='$.'+key,before=signature(old,key),after=signature(new,key))
            for key in sorted(set(old)|set(new)) if signature(old,key)!=signature(new,key)]


def run(mode,retries):
    if mode not in MODES:
        raise ValueError('unknown scenario')
    respond=simulator(mode)
    calls=[]

    def traced(feedback):
        raw=respond(feedback)
        calls.append((feedback,raw))
        return raw

    result=main.extract(traced,retries)
    steps=[]
    previous=None
    for i,(feedback,raw) in enumerate(calls):
        obj,issues=inspect_output(raw)
        error=result['errors'][i] if i<len(result['errors']) else None
        if bool(error)!=bool(issues):
            raise RuntimeError('diagnostic mismatch')
        steps.append(dict(number=i+1,feedback=feedback,raw=raw,error=error,issues=issues,
                          changes=changes(previous,obj) if i else None,
                          remaining=retries-i,passed=error is None))
        previous=obj
    passed=result['value'] is not None
    return dict(version=2,mode=mode,retries=retries,attempts=len(steps),
                rules=RULES,steps=steps,value=result['value'],
                decision='通过' if passed else '人工复核',
                reason='严格校验通过，停止请求' if passed else '重试预算耗尽，未接受任何候选',
                engine='main.extract + main.validate / synthetic only')
