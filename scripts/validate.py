#!/usr/bin/env python3
"""اعتبارسنجی spec در برابر جدول کدها.

هدف این نیست که spec «معتبر OpenAPI» باشد، آن کار redocly است. هدف این است
که چیزهایی که همیشه بی‌صدا از هم واگرا می‌شوند، بلند شکست بخورند:

  ۱. enum هر کد در spec، در برابر جدول متناظرش در codes/ (برای نسخه‌هایی که جدول دارند)
  ۲. هر مسیری که operationId، summary، description یا tag ندارد
  ۳. هر ارجاع شکسته یا مدل بی‌استفاده

مرجع نسخه ۳ شامل قرارداد تأییدشده تیم سرویس و افزوده‌های Swagger است.
اطلاعات تأییدشده صرفاً به دلیل نبودن در Swagger حذف نمی‌شوند.

فیلد confirmed نبود تأیید مستقل رفتار را نشان می‌دهد. نبود تأیید رفتار هشدار است و با --gaps گزارش می‌شود.

    python3 scripts/validate.py            بررسی و گزارش
    python3 scripts/validate.py --gaps     فقط فهرست شکاف‌ها، برای پیگیری
    python3 scripts/validate.py --strict   هشدار هم شکست حساب می‌شود
"""

import sys
import pathlib

import html
import re
import unicodedata
import hashlib
import xml.etree.ElementTree as ET

try:
    import yaml
except ImportError:
    sys.exit("PyYAML لازم است:  pip install pyyaml")

ROOT = pathlib.Path(__file__).resolve().parent.parent


def visible_line(line):
    line = html.unescape(line)
    # An image's alt text is its accessible label, not its HTML attributes.
    line = re.sub(r'<img\b[^>]*\balt="([^"]*)"[^>]*>', r"\1", line)
    line = re.sub(r"<[^>]+>", "", line)
    line = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", line)
    return line


def persian_letter(char):
    return unicodedata.category(char).startswith("L") and "ARABIC" in unicodedata.name(char, "")


def check_readmes():
    errors = []
    files = sorted(p for p in ROOT.rglob("*") if p.is_file() and p.name.lower().startswith("readme") and p.suffix.lower() == ".md" and ".git" not in p.parts)
    for path in files:
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            text = visible_line(line)
            if not any(persian_letter(c) for c in text):
                continue
            first = next((c for c in text if c.isalnum()), "")
            if not persian_letter(first):
                errors.append(f"{path.relative_to(ROOT)}:{number}: Persian line must start with a Persian word: {line}")
    return files, errors



# جدول کدها، و جایی در اسکیما که enum متناظرش می‌نشیند.
TABLES = [
    ("error-codes.yaml", ["ErrorCode"], "کد خطا"),
    ("status-codes.yaml", ["StatusItem", "properties", "StatusCode"], "کد وضعیت"),
    ("template-status.yaml", ["TokenListDetail", "properties", "Status"], "وضعیت قالب"),
]
V4_TABLES = [
    ("error-codes.yaml", ["ApiErrorType"], "کد خطا"),
    ("status-codes.yaml", ["ApiMessageStatus"], "کد وضعیت تحویل"),
    ("template-status.yaml", ["TokenListItemStatus"], "وضعیت قالب"),
    ("campaign-status.yaml", ["CampaignProgressStatus"], "پیشرفت کمپین"),
    ("campaign-filter-status.yaml", ["CampaignState"], "فیلتر کمپین"),
    ("campaign-recipient-status.yaml", ["SentMessageStatus"], "وضعیت گیرنده کمپین"),
]
URL_V1_TABLES = [
    ("result-codes.yaml", ["PanelResult"], "نتیجه پنل"),
]
SOAP_TABLES = [
    ("error-codes.yaml", ["SoapErrorCode"], "کد خطای SOAP"),
    ("status-codes.yaml", ["DeliveryStatus"], "وضعیت تحویل SOAP"),
    ("message-types.yaml", ["MessageType"], "نوع پیام SOAP"),
]

SOAP_ENDPOINTS = {"soap-v1": "/ws/v1/ws.asmx", "soap-v2": "/ws/v2/ws.asmx"}

errors = []
warnings = []
gaps = []


def load(path):
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def find_enum(node):
    """اولین enum را در یک زیردرخت اسکیما پیدا می‌کند.

    مسیر ثابت کافی نیست: یک فیلد nullable، enumش را داخل oneOf می‌برد و
    هر مسیر سفت‌وسختی می‌شکند.
    """
    if isinstance(node, dict):
        if isinstance(node.get("enum"), list):
            return node["enum"]
        for value in node.values():
            found = find_enum(value)
            if found is not None:
                return found
    elif isinstance(node, list):
        for value in node:
            found = find_enum(value)
            if found is not None:
                return found
    return None


def row_exists(row):
    """آیا این کد در نسخه جاری سرویس وجود دارد."""
    if "exists" in row:
        return bool(row["exists"])
    return bool(row.get("in_api") or row.get("confirmed"))


def dig(node, keys):
    for key in keys:
        if not isinstance(node, dict) or key not in node:
            return None
        node = node[key]
    return node


def check_codes(label, version_dir, schemas):
    tables = {"v4": V4_TABLES, "url-v1": URL_V1_TABLES, "soap-v1": SOAP_TABLES, "soap-v2": SOAP_TABLES}.get(label, TABLES)
    for filename, keys, what in tables:
        table_path = version_dir / "codes" / filename
        node = dig(schemas, keys)
        # A version without this response model has no corresponding code enum to reconcile.
        if node is None:
            if table_path.exists():
                errors.append(f"{label}: مسیر {'.'.join(keys)} در spec پیدا نشد")
            continue
        if not table_path.exists():
            errors.append(f"{label}: {filename} نیست")
            continue
        enum = find_enum(node)
        if enum is None:
            errors.append(f"{label}: {'.'.join(keys)} در spec enum ندارد")
            continue

        table = load(table_path)
        rows = []
        for row in table.get("codes") or []:
            if "code_range" not in row:
                rows.append(row)
                continue
            bounds = row["code_range"]
            if ("code" in row or not isinstance(bounds, list) or len(bounds) != 2
                    or any(type(bound) is not int for bound in bounds) or bounds[0] > bounds[1]):
                errors.append(f"{label}: code_range در {filename} باید دو کران صحیح صعودی و بدون code باشد")
                continue
            rows.extend(dict(row, code=code) for code in range(bounds[0], bounds[1] + 1))
        in_spec = set(enum)
        # هر کد باید در قرارداد منتشرشده پشتوانه داشته باشد.
        expected = {r["code"] for r in rows if row_exists(r)}

        for code in sorted(in_spec - expected):
            errors.append(f"{label}: {what} {code} در enum spec هست ولی در {filename} پشتوانه‌ای ندارد")
        for code in sorted(expected - in_spec):
            errors.append(f"{label}: {what} {code} در {filename} هست ولی در enum spec نیست")

        seen = set()
        for row in rows:
            code = row["code"]
            if code in seen:
                errors.append(f"{label}: {what} {code} در {filename} تکراری است")
            seen.add(code)

            if row_exists(row) and not row.get("fa"):
                gaps.append((label, what, code, "موجود است ولی شرحی ندارد"))
                warnings.append(f"{label}: {what} {code} موجود است ولی شرحی ندارد")
            elif not row.get("confirmed"):
                if table.get("sources", {}).get("verification") == "published-swagger-only":
                    reason = "فقط Swagger بررسی شده؛ تأیید مستقل سرویس انجام نشده است"
                else:
                    reason = "شاهد تأیید مستقل ثبت نشده است"
                gaps.append((label, what, code, reason))
                warnings.append(f"{label}: {what} {code} تأیید نشده، {reason}")


def check_operations(label, spec):
    seen_ids = {}
    for path, item in (spec.get("paths") or {}).items():
        for method, op in item.items():
            if method not in ("get", "post", "put", "patch", "delete"):
                continue
            where = f"{label}: {method.upper()} {path}"
            for field in ("operationId", "summary", "description"):
                if not op.get(field):
                    errors.append(f"{where} فیلد {field} ندارد")
            if not op.get("tags"):
                errors.append(f"{where} tag ندارد")
            op_id = op.get("operationId")
            if op_id:
                if op_id in seen_ids:
                    errors.append(f"{where} operationId تکراری با {seen_ids[op_id]}")
                seen_ids[op_id] = where
    return seen_ids


def check_refs(label, spec, schemas):
    def walk(node, trail):
        if isinstance(node, dict):
            ref = node.get("$ref")
            if isinstance(ref, str):
                prefix = "#/components/schemas/"
                if not ref.startswith(prefix):
                    errors.append(f"{label}: ارجاع ناشناخته {ref} در {trail}")
                elif ref[len(prefix):] not in schemas:
                    errors.append(f"{label}: ارجاع شکسته {ref} در {trail}")
            for key, value in node.items():
                walk(value, f"{trail}/{key}")
        elif isinstance(node, list):
            for index, value in enumerate(node):
                walk(value, f"{trail}[{index}]")

    walk(spec.get("paths"), "paths")
    walk(schemas, "components/schemas")

    used = set()

    def collect(node):
        if isinstance(node, dict):
            ref = node.get("$ref")
            if isinstance(ref, str) and ref.startswith("#/components/schemas/"):
                used.add(ref.rsplit("/", 1)[-1])
            for value in node.values():
                collect(value)
        elif isinstance(node, list):
            for value in node:
                collect(value)

    collect(spec.get("paths"))
    collect(schemas)
    for name in sorted(set(schemas) - used):
        warnings.append(f"{label}: مدل {name} به آن ارجاعی نیست")


def check_soap(version_dir, spec, schemas):
    label = version_dir.name
    endpoint = SOAP_ENDPOINTS[label]
    wsdl_path = version_dir / "service.wsdl"
    if not wsdl_path.exists():
        errors.append(f"{label}: service.wsdl نیست")
        return
    try:
        wsdl = ET.parse(wsdl_path).getroot()
    except ET.ParseError as error:
        errors.append(f"{label}: WSDL نامعتبر است: {error}")
        return
    ns = {"w": "http://schemas.xmlsoap.org/wsdl/", "s": "http://www.w3.org/2001/XMLSchema"}
    methods = [item.get("name") for item in wsdl.findall("w:portType/w:operation", ns)]
    operation = dig(spec, ["paths", endpoint, "post"]) or {}
    documented = operation.get("x-soap-operations", [])
    if [item.get("name") for item in documented] != methods:
        errors.append(f"{label}: فهرست عملیات SOAP با WSDL یکسان نیست")
    namespace = wsdl.get("targetNamespace")
    actions = {item.get("name"): item.get("soapAction") for item in documented}
    bindings = wsdl.findall("w:binding", ns)
    if not bindings:
        errors.append(f"{label}: binding در WSDL نیست")
        return
    for binding in bindings:
        for item in binding.findall("w:operation", ns):
            action = next((child for child in item if child.tag in (
                "{http://schemas.xmlsoap.org/wsdl/soap/}operation",
                "{http://schemas.xmlsoap.org/wsdl/soap12/}operation")), None)
            if action is None or actions.get(item.get("name")) != action.get("soapAction"):
                errors.append(f"{label}: SOAPAction متد {item.get('name')} با WSDL یکسان نیست")
    addresses = [child.get("location") for port in wsdl.findall("w:service/w:port", ns) for child in port]
    expected_addresses = [server["url"].rstrip("/") + endpoint for server in spec.get("servers", [])]
    if not addresses or any(address not in expected_addresses for address in addresses):
        errors.append(f"{label}: نشانی HTTP با WSDL یکسان نیست")
    for item in documented:
        name = item.get("name")
        if item.get("request") != {"$ref": f"#/components/schemas/{name}"} or item.get("response") != {"$ref": f"#/components/schemas/{name}Response"}:
            errors.append(f"{label}: مدل درخواست یا پاسخ متد {name} با WSDL یکسان نیست")
    for definition in wsdl.findall("w:types/s:schema/*", ns):
        name = definition.get("name")
        sequence = definition.find("s:complexType/s:sequence", ns) if definition.tag.endswith("}element") else definition.find("s:sequence", ns)
        if sequence is None:
            if definition.find("s:complexType", ns) is None:
                continue
            sequence = []
        model = schemas.get(name, {})
        if model.get("xml") != {"name": name, "namespace": namespace}:
            errors.append(f"{label}: نام یا namespace مدل {name} با WSDL یکسان نیست")
        expected_order = [field.get("name") for field in sequence]
        expected_required = [field.get("name") for field in sequence if int(field.get("minOccurs", "1")) > 0]
        if model.get("x-xml-sequence") != expected_order or list(model.get("properties", {})) != expected_order:
            errors.append(f"{label}: ترتیب یا نام عناصر {name} با WSDL یکسان نیست")
        if model.get("required", []) != expected_required:
            errors.append(f"{label}: فیلدهای الزامی {name} با minOccurs در WSDL یکسان نیستند")
        for field in sequence:
            field_name = field.get("name")
            value = model.get("properties", {}).get(field_name, {})
            expected = {"x-xsd-type": field.get("type"), "x-xsd-min-occurs": int(field.get("minOccurs", "1")),
                        "x-xsd-max-occurs": field.get("maxOccurs", "1"), "x-xsd-nillable": field.get("nillable", "false") == "true"}
            if any(value.get(key) != expected_value for key, expected_value in expected.items()):
                errors.append(f"{label}: مشخصات XSD فیلد {name}.{field_name} با WSDL یکسان نیست")
            if value.get("xml", {}).get("name") != field_name or value.get("xml", {}).get("namespace") != namespace:
                errors.append(f"{label}: نام XML فیلد {name}.{field_name} با WSDL یکسان نیست")
            repeated = field.get("maxOccurs", "1") != "1"
            if repeated and value.get("type") != "array":
                errors.append(f"{label}: فیلد تکرارشونده {name}.{field_name} آرایه نیست")
            scalar = value.get("items", {}) if repeated else value
            scalar_types = scalar.get("type", [])
            nullable = "null" in (scalar_types if isinstance(scalar_types, list) else [scalar_types]) or any(item.get("type") == "null" for item in scalar.get("anyOf", []))
            if nullable != expected["x-xsd-nillable"]:
                errors.append(f"{label}: nullable فیلد {name}.{field_name} با nillable در WSDL یکسان نیست")
            qname = field.get("type")
            resolved = schemas.get(scalar.get("$ref", "").rsplit("/", 1)[-1], scalar)
            expected_type = {"s:string": "string", "s:int": "integer", "s:long": "integer", "s:double": "number", "s:boolean": "boolean"}.get(qname)
            if expected_type:
                actual_types = resolved.get("type", [])
                actual_types = actual_types if isinstance(actual_types, list) else [actual_types]
                if expected_type not in actual_types or set(actual_types) - {expected_type, "null"}:
                    errors.append(f"{label}: نوع فیلد {name}.{field_name} با WSDL یکسان نیست")
                expected_format = {"s:int": "int32", "s:long": "int64", "s:double": "double"}.get(qname)
                if expected_format and resolved.get("format") != expected_format:
                    errors.append(f"{label}: قالب عددی فیلد {name}.{field_name} با WSDL یکسان نیست")
            elif qname and qname.startswith("tns:"):
                expected_ref = "#/components/schemas/" + qname.split(":", 1)[1]
                references = [scalar.get("$ref")] + [item.get("$ref") for item in scalar.get("anyOf", [])]
                if expected_ref not in references:
                    errors.append(f"{label}: نوع مرکب فیلد {name}.{field_name} با WSDL یکسان نیست")
    expected_hash = dig(spec, ["x-source-verification", "wsdl", "sha256"])
    if hashlib.sha256(wsdl_path.read_bytes()).hexdigest() != expected_hash:
        errors.append(f"{label}: هش منبع WSDL با فایل قرارداد یکسان نیست")
    inventory_path = version_dir / "codes" / "http-status.yaml"
    if not inventory_path.exists():
        errors.append(f"{label}: فهرست HTTP نیست")
        return
    inventory = load(inventory_path)
    entries = inventory.get("operations", [])
    if (len(entries) != 1 or entries[0].get("method") != "POST" or entries[0].get("path") != endpoint
            or entries[0].get("operation_id") != operation.get("operationId")
            or entries[0].get("soap_operations") != methods or entries[0].get("responses") != operation.get("responses")):
        errors.append(f"{label}: فهرست HTTP با عملیات SOAP یا پاسخ‌های spec یکسان نیست")


def check_version(version_dir, quiet):
    label = version_dir.name
    spec_path = version_dir / "openapi.yaml"
    if not spec_path.exists():
        errors.append(f"{label}: openapi.yaml نیست")
        return

    spec = load(spec_path)
    schemas = spec.get("components", {}).get("schemas", {})

    check_codes(label, version_dir, schemas)
    op_ids = check_operations(label, spec)
    check_refs(label, spec, schemas)
    if label in SOAP_ENDPOINTS:
        check_soap(version_dir, spec, schemas)

    for table_path in sorted((version_dir / "codes").glob("*.yaml")):
        table = load(table_path)
        if table.get("resolved") is False:
            question = table.get("conflict", {}).get("question", "")
            warnings.append(f"{label}: {table_path.name} حل‌نشده است. {question}")

    if not quiet:
        soap_count = len(dig(spec, ["paths", SOAP_ENDPOINTS[label], "post", "x-soap-operations"]) or []) if label in SOAP_ENDPOINTS else 0
        soap_summary = f"، {soap_count} عملیات SOAP" if soap_count else ""
        print(f"{label}: {len(spec.get('paths') or {})} مسیر، {len(op_ids)} عملیات HTTP، {len(schemas)} مدل{soap_summary}")


def main():
    only_gaps = "--gaps" in sys.argv
    strict = "--strict" in sys.argv

    specs = ROOT / "specs"
    versions = sorted(p for p in specs.iterdir() if p.is_dir()) if specs.exists() else []
    if not versions:
        sys.exit("هیچ نسخه‌ای در specs/ نیست")

    for version_dir in versions:
        check_version(version_dir, quiet=only_gaps)

    _, readme_errors = check_readmes()
    errors.extend(readme_errors)

    if only_gaps:
        if not gaps:
            print("هیچ شکاف تأییدنشده‌ای نمانده است.")
            return
        print("شکاف‌های تأییدنشده، برای پیگیری از سمت پنل:")
        print()
        width = max(len(g[1]) for g in gaps)
        for label, what, code, reason in gaps:
            print(f"  {label}  {what.ljust(width)}  {str(code).rjust(3)}   {reason}")
        print()
        print(f"{len(gaps)} مورد")
        return

    for line in warnings:
        print(f"  هشدار  {line}")
    for line in errors:
        print(f"  خطا    {line}")

    print()
    print(f"{len(errors)} خطا، {len(warnings)} هشدار")
    if errors or (strict and warnings):
        sys.exit(1)


if __name__ == "__main__":
    main()
