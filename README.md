# Hanafubuki v2 extension registry

[简体中文](#简体中文)

Official extension marketplace for [Hanafubuki](https://github.com/licyk/Hanafubuki)
0.5.0 or newer (the v2 extension system). The extensions currently listed require Hanafubuki 0.5.3, 0.5.4 or 0.5.5 or newer, as recorded per entry; Hanafubuki 0.5.5 or newer is recommended. [`extensions.json`](extensions.json)
is the canonical catalog; [`registry.json`](registry.json) is a generated,
byte-identical alias for hosts using that filename. The host must fetch either
file from the `licyk/hanafubuki-extension` repository's `main` branch.

A listing is not a security review. Only install extensions you trust: extension
code runs with the access available to the extension runtime and host API.
Inspect the source and verify the release archive and SHA-256 if in doubt. The
v2 registry itself does not attest or sign packages or promise a permissions
review.

## Registry format (schema 2)

```json
{
  "schema": 2,
  "extensions": [
    {
      "id": "com.example.greeter",
      "name": { "en": "Greeter", "zh": "问候" },
      "author": "Example",
      "description": { "en": "Greets you.", "zh": "向你问好。" },
      "homepage": "https://github.com/example/greeter",
      "packageUrl": "https://github.com/example/greeter/releases/download/v1.0.0/com.example.greeter-1.0.0.zip",
      "latestVersion": "1.0.0",
      "minHostVersion": "0.5.0",
      "updateFeedUrl": "https://github.com/example/greeter/releases/latest/download/latest.json"
    }
  ]
}
```

All the fields shown are required by this official catalog:

| Field | Meaning |
| --- | --- |
| `id` | Reverse-DNS ID (max 128 bytes), identical to `extension.json`. |
| `name` | Text or non-empty language map. |
| `author` | Publisher's name. |
| `description` | Non-empty `en` and `zh` descriptions. |
| `homepage` | Canonical HTTPS GitHub repository URL. |
| `packageUrl` | Exact tag-versioned ZIP URL. Must agree with ID, version and repository. |
| `latestVersion` | Stable `MAJOR.MINOR.PATCH` version of that archive. |
| `minHostVersion` | Informational stable host version, at least 0.5.0; the actual extension manifest enforces compatibility. |
| `updateFeedUrl` | Stable `latest.json` release feed URL, as declared by the extension manifest. Used by the host for update checks; it is not the package archive URL. |

Hanafubuki 0.5.0 installs directly from `packageUrl`. Do **not** link `latest.json`
there. The old `update_url` key is an alias of `packageUrl` in the v2 host parser;
using both can cause an entry to be rejected, and pointing `update_url` at a feed
would install the wrong file. Hanafubuki 0.5.3 separates update checks from package installation and uses `updateFeedUrl` for release metadata.

## Adding or releasing an extension

1. Publish the release from its extension repository after tests pass. Use the
   exact manifest ID and version and the `v<version>` tag, with a matching ZIP
   and `latest.json` asset.
2. Add or update its entry in **`extensions.json`**. Keep the entries sorted by
   ID and update the version and versioned ZIP URL together.
3. Run `python scripts/check.py --sync` to regenerate the alias, followed by
   `python scripts/check.py` and `python -m unittest discover -s scripts -p 'test_*.py'`.
4. Check the actual release assets and their contents, including archive digest,
   manifest ID/version and feed. Only then publish the registry change. These
   offline checks do not prove that an URL is online or an asset trustworthy.

The release `latest.json` remains a feed of package records, for example:

```json
[
  {
    "version": "1.0.0",
    "download_url": "https://github.com/example/greeter/releases/download/v1.0.0/com.example.greeter-1.0.0.zip",
    "sha256": "64 lowercase hexadecimal characters",
    "platform": "any",
    "architecture": "any"
  }
]
```

Platform values are `windows`, `linux`, `macos` or `any`; architecture values
are `x86_64`, `aarch64` or `any`. `schema/extensions.schema.json` describes the
catalog for editors. The standard-library checker also verifies cross-field
agreement and filename alias parity; CI runs it and its regression tests.

## 简体中文

[Hanafubuki](https://github.com/licyk/Hanafubuki) 0.5.0 或以上版本（v2 扩展系统）的
官方扩展市场目录。当前收录扩展最低宿主要求为 0.5.3、0.5.4 或 0.5.5，详见各条目的 minHostVersion；推荐使用 0.5.5 或以上版本。[`extensions.json`](extensions.json) 是唯一数据源；
[`registry.json`](registry.json) 是自动生成、字节一致的别名。宿主应从现有
`licyk/hanafubuki-extension` 仓库的 `main` 分支读取其中一个文件。

列出扩展不等于经过安全审核。请只安装信任的扩展，扩展代码具有运行时和宿主 API
提供的访问能力。必要时检查源码，并验证实际发布包及 SHA-256。目录不负责签名，
不承诺安装前权限审核。

### v2 格式（schema 2）

| 字段 | 含义（均必填） |
| --- | --- |
| `id` | 反向域名扩展 ID（最多 128 字节），与 `extension.json` 一致。 |
| `name` | 名称，可为文本或语言映射。 |
| `author` | 发布者。 |
| `description` | 非空中英文（`en` 和 `zh`）介绍。 |
| `homepage` | 规范的 HTTPS GitHub 仓库链接。 |
| `packageUrl` | 精确的版本 tag ZIP 地址，与仓库、ID、版本必须一致。 |
| `latestVersion` | 发布包的稳定版本 `MAJOR.MINOR.PATCH`。 |
| `minHostVersion` | 最低宿主版本元数据（不低于 0.5.0）；具体兼容性由扩展清单决定。 |
| `updateFeedUrl` | 扩展清单中的 `latest.json` 稳定更新源，用于宿主检查更新，不作为安装包地址。 |

v0.5.0 市场直接安装 `packageUrl` 指向的 ZIP，不能把 `latest.json` 作为该地址。
宿主解析器将旧的 `update_url` 视为 `packageUrl` 别名，两者同时存在可能导致条目被跳过。
自动更新是否可用取决于宿主实现，`updateFeedUrl` 本身并不保证自动更新。

### 添加及更新扩展

1. 测试通过后，在扩展仓库发布对应 `v<version>` tag 的真实 ZIP 和 `latest.json`。
2. 只修改 `extensions.json`，同时更新版本号和精确 ZIP 链接，并按 `id` 排序。
3. 执行 `python scripts/check.py --sync` 重新生成 `registry.json`，再执行
   `python scripts/check.py` 与 `python -m unittest discover -s scripts -p 'test_*.py'`。
4. 核对真实发布资产、清单 ID 和版本、SHA-256、更新源均匹配后才发布市场变更。
   本地检查不联网，不证明链接已发布或资产可信。

发布的 `latest.json` 仍使用 `version`、`download_url`、`sha256`、`platform`、
`architecture` 字段；平台取 `windows`、`linux`、`macos` 或 `any`，架构取
`x86_64`、`aarch64` 或 `any`。

`schema/extensions.schema.json` 描述文件格式；标准库检查脚本同时验证跨字段一致性、
排序、ID 唯一性及两个文件完全一致。CI 执行检查和回归测试。
