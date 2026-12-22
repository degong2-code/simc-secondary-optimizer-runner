#!/usr/bin/env python3
"""Adapter to existing v098 builder; no new profile generator."""
from __future__ import annotations
import base64,functools,hashlib,json,pathlib,sys,zlib
import v098_target_user_scenario_bootstrap as bootstrap
import v217_stage_execution_engine as engine
import v212_environment_manifest as installed_manifest

SCHEMA="v218_v098_profile_stage_adapter_v1"
STAGE_ID="v098_target_profile"
STAGE_VERSION="v098_profile_stage_v1"
OUTPUTS={"profile":"profile.simc","scenario":"scenario.json",
         "fillers":"fillers.json","manifest":"manifest.json",
         "bootstrap_result":"v098_bootstrap_result.json"}

def _data_path(path):
    path=pathlib.Path(path).expanduser()
    if not path.is_file() or path.is_symlink():
        raise engine.StageExecutionBlocked("V218_PROFILE_DATA_INPUT_MISSING")
    return path


def _fingerprint(raw):
    return {"sha256":hashlib.sha256(raw).hexdigest(),"size":len(raw)}


def _sha_file(path):
    return _fingerprint(_data_path(path).read_bytes())

# Reuse the same optimized import traversal for profile and A7 readers.
from ssfindout_code_fingerprint import (module_dependency_fingerprint as _profile_module_dependency_fingerprint,
                                        reader_parsed_imports)

# Release-owned exact source observations, NOT persisted/user-supplied cache.
# Generated using the original v217 ast.walk algorithm on identical public
# runner bytes under CPython 3.12.16 and 3.13.5; the tables matched byte for byte.
# Each entry is [raw source SHA256, ALL absolute import names], including
# unresolved names. The reader independently checks each current file SHA
# and resolves every name again. Changed files still use the original parser.
# v218 itself is intentionally excluded (no self-referential digest).
# These observations are part of trusted product source, not an admission,
# receipt, closure, or authority for any external payload.
_PROFILE_IMPORT_INDEX = (
    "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"
    "PKI2ur7igOaFmX3TR9gSdB2QGuVFul2O59WlQb6FQjGK0qUbS1WSMyVzRRBHNknjbMoh+OAh6q2rsaQqs/QGUtG9iJtbwsxulw+v"
    "rv6Av9/8+N3BJ3/85ZcfP/6t0O0wufHzn/a5/eMnNI5aMNrCRt1NXhyrAyy6antp8DQ8GXXsDkdvuxsf6C/7u33cbjeHN4BGhxTr"
    "K1I+++zqD+Dln4Z3Rwf8t59/+PPkgIOLs6XAozOmI2V9zldUOllQ5+d//vHHH3765eM/Lv7HDz/9948//Ty3hM3tl5ogksvBy6v/"
    "mnb0PVe1Ovzw2826LT8Nxfr2n/6Bpfw5SXay5sfLSmXsqMBqeuwSfZb5Pn316ptvf/mhI9J0utoRe+5Mfb/d7WrJFLr/vCyb7foS"
    "EX7aGv6Kjstz+NqE4SF7i6KvYrab57I8ff3q5x8/fvvdN39afPfnv3z8M5bmfy1++V8/fvz5a0L603Y6EPTTJ+9v8qAoOQFu9H0O"
    "qL6lm+VqSYP+DSDy4KqmvyWeSk/lxZ8W11/q9sFj+X6+0Mlyk+dPi6bdhvM9e9M+DyjyYQFWm/Wn7f16ZOSu3B7sxMOJ7mNtf930"
    "Xxp4th/7mCgYws65jt8xpZtuXTTY+TcWEr/txsl1DwwB0yHV1MG8z1apxc2Xu+txG/fMUL4cPPfbuuWcsXun6rqHGl1Icvc0zonR"
    "fYwnXS3Lr7xqn5cjlRwHH4yU6fDKsvSK6LPXfnG3Xa55AVeQPh0XHsxijjvQhv7XhwzTQbjuphxW0Q7aEFcOxA4mxK7rGUO6WjFp"
    "ud7tjeo5X+o3YndG3CudL3O+xSV/Ry/tftxwg2E7n7vFBRMb/vLx0GK3Tre76/6QOULm7O5vb/dx5Q9nyY/057yBV4vb6y+7ZelK"
    "H8/8Sl2mT+vNjuZ/4ym19ih05vdHWhzQAbg5b7E7x5COkwdro53oTcvOBwFUDvQNDG0tFy1OTQfnnco6R1MpWW1yrVRgbWSYjBwK"
    "XKMKF9iJh6FcU8bBydi1E867h4lwNdPsQlMG8+C8Z69aNJqIS59RdByeYmChmKpziZgKF61kW6K5vi77vInMq96+pVn+gmFmZzwG"
    "o9enKpMUNmlorWTjRFQmS8PF6TRsPhswfRJZB8h9SM5gFFfWFSYZAli6JBj0jJPqhPNijCQorrZUret8PCmTV65YwgPCHJU+5GKE"
    "JRU4f1/k6EskJWRymrgIQLrAR753Pk14TMbaD1oVjlavlWs2y2o0l3GPQtVMwdRqDcUCHvIxcUkBq9lNVhSH2lV8K73E4zTpbz7l"
    "ABomdMobPVr+nOLvCiVvZSlc1E77LGwO1hZnRSmNZGHnX4nOcAFG64UNJtpqZAvNv0t6+vHEqGFCcxzoYy1740LQnFwjGuz3mDwW"
    "rjEn4cm9MU13xexjaFnA5Cesq9LYCzV7/L+Q75N7fzYBZHK1X+0TnD6eOHaiMBB+8jxidLAEV5PURbfWdLM6dvV1agxWySjJCqvw"
    "qVWJvE22kU7agcFccpStaO5fzR/7Fqc2A52OHamMtc+ICvRF0MlJUYIDpXLMtmloGgKRorKhVNdCUTVUjscHEYXVipqAEAF1ht+Y"
    "DmQZ5SfXGeQ8DK04r91AyOuohQs1lAyLzNqut0NuQmCDOC2tiPwUxnLhXyffpKrqC93jr7SWz5uuE2ZVT+PJcMRRetpmveMUnhwF"
    "H5Ano3VNoZGvIsRkkm5B+iKy0lSSaBpMbppX1RUVSL1toaRTYerTQVFTpBwocXrEKGhj9YbLwbkMNeGpEDXjfWngpupEjdooaSB7"
    "k2kRgNAkit5nH6XGcDN72w/Pc9QVMu4xHYMXlTjrr0qudZadkbakplrQnus12aIVM77AijiA05bx5D4FmJ6uvV0p4Ym8galAuRle"
    "q54MvK963k63y0c1Z6xREB3Jxa5Sj4DgxSJQAj530lkJeVOLzVWVoKJRQLRJZxW5xjdQSjMvi68+UqL10mKLg0+PBpfy4dveQ37s"
    "wj//9Kcnn59tAfKscO7jDw687k8u4O3mlkb0Cun1W/q0WdSs9qbTGKzvlE8Z8r54YG1nuScS5GstGfjKwEwC3oYwBpDVQI5WKq4k"
    "rKA8s60p6fKiFWC/2eAsHV9eHfuM//n7Zv3Swpj/ZlbpSclO6VQvNzL2EUd+9cnkn4H0t/u+O5ADWfloZFSRM1aBY0LX4ChZPiQS"
    "FCgRNzGoGSZA1CQ4jbX6mAGQxMtOO1/SD+ff2lbRi7/TdtPHVPB+4RObMRGpGes5yUgRdgFBFiVhAjZJ1poyzD0hNfA6RJQX0jRJ"
    "vunSspGcTVtCfOER88wCbk8WZ0afomHGE073wZIs2oQQogsEwUk2a+sht6WPysPkjqo57mhDmDWfu3rnUpCpBG2sqlLlN573nJr+"
    "Jzo4nSPKifUfKeU64Mq++VEZ9rGZecSxVmt2uZDVTQByRRg4FSBCBJj6nKqfyYViALmAvmLjtgDCkFCwbHMkKd+PUJfTYeKoZqDG"
    "dPD4EPZCFCtBoJnUREgi+VwiEDs4B1pchgo41nzNugIsudawn3yDcHPAXTH68I6s0/egmtPNawaKP3ewNTdI/uQBjrEdN/Zfv1sC"
    "btXlrmwA/Ps2QzALMx7u72lb+SCjM2FWKdNqlld/6vpIZxpHjOjWhaeTfvxcY8uMSlFC73ByPdafWDt5w11cYNhRAvQWABO+RIHN"
    "R54CZGhO3otoNTXrfkdSc5j3jMUcy1QLL5L0mGZ0zVmSRcukTckWHA78pEwgG4LjiitcT18ohvmwoC3stepeNvfzm3tOeskrDdee"
    "VCcOU0cLiPtJFiAXLiNYawYhpOTCijAFShEGqgWUqiZ6B20TuNCMgEmqLEHFXlR4YtpOH541PstSeHzQ9ZSxKYaahUqpZbLONcsd"
    "VGTIUlIpPiZupAlQkE0kZW2MBBAdpfWesnelybeuGDIBgV+LiqJ4RLbOPzLYEYcAKdhQg/JYLlZ7WECI9SilqjlrFT2lkENL1QTY"
    "tVzEDqDJ+mCVAHGizPFNUOmcLRzl3qwdmLdLD+lP9MeCMNx+z1dfnFS6qSKjrjZAjJnYBJS8s0GyB5ZExdb21mDpi4tZi1KTteYN"
    "5NZ5X8pxdTVrbx4NZhjrandtfXMiTdzcN1htnTGWm0FFVQD+2HmhSCegmaybLwTWdjJV9so1/aK62td3N6se128fv4OZ8P2ffhwv"
    "9AmKPOch0+KEPfjF/337PCtjt3pFRA9NmiQH3W3OhjBMXL8axUx3UG8HobSjVeuG3S3S9m7ZBvfj1PWrb4YX/3XFjsN6djxDogVH"
    "MoNTtuV6SFiY/MpyzTri4JkG1pqMhhmlf0lspSZZZYDiE8kmXZJyqpJqbLlm6wAFZALPuQquai6kEFsQFqJD23fu4zShPs/5fCdD"
    "iCajgCaqZL86hfIUslRifLtI97j2cNdhMU8+8T5DyACzV8GtcFpKrsTqIdalrZ68IRclNemoK9ARTYWdmFxoATo+emsvKW85S7Sf"
    "ouC+zHUyVhddXewibKHDTUtkiOuuSTxxaDHBUgFyi57Pg2xOGGlq6j5Ql5/Vnly2kX6Kw5klceFXJZVN+FNMy5lL8he2ikpTUjij"
    "SzVcgov4EDBAOEPvhGje0BF8rkr7rNoF+9YyikQS1gmbsvc2wdZNnCRWpbZZ+QYYKlL0Bii/OtBXOhiBtVh2AlO7vEXLVD26MwWZ"
    "XrrvBqKc3Hn7UA2fQAAntIRpk7liiHFOYrvIoC3woiwyEbCTzxb7AhaD005rZwo3ehT06i47r4xPHKY5I0JxdIQoPomXxRthuIhS"
    "qprPN2RtQRk+v9CCT7xh9iSjZNfvxBnRYnZc2IfkW2dlnmoi9bJo/onKBPMCeaeOuU4Lau9719T1cscB0KMO+qcD98H0kC4JmTXV"
    "mHF7u0pLDhYum+0Yh6Gk3LPB8BgDN3RxPtgh5bAZo06wU23gDe45bqSy5GQzyFfSgYNeZBK58JG5hiEH898YJ3WAmlDKef+mtZnO"
    "n9wMUzweQTseERaXmw7417F4ginnLCwBPLtywdeKnUpUg+Q6QNwqhfvjaRbdIQoSzn4Ns26q4NRp7jxr05+XEi9PE5puZT9ZQ+F8"
    "jYO4P2E8yOS/JD9/bhp/l5wCRJd299t+Az1N5u9y9IMZJOSxwM5hFp1jeW6C/ZuGep6Iwhw2x5EV3CP2hm0A3m9OFt0A71wVEoA8"
    "lKKaNkZpXbzVQEmyNYATIYSySgLHS26s+c47Y57de77ix6DCKjvioImTl01oG23D32q1czpLWEXWNNVYRnAlWGklrOCWmvOxcGNA"
    "+bbmydRJx+EVmKCnTz8Ga21/cje/ftjhxavFH/70zc//ffHztz/8+HHx408//LeP3/7y3Q9//vnMt6CEdx2emhjElvdiLDtzZujm"
    "t90Zrf/CckhDGlKlW06h4iD+2V/l5+fuMcy7dailtJsAIF/xhPlFWOeNUorO+pKPxCd8OHMQPnFaN+tE5uRZ3tyMovn+4g9zXKiv"
    "TjCai9xekUQ0rcNP+hG6q7ILXOvmzQu1pdXD05wpoaQPIOvjcQfK+70LLemHuHYe+k99HNO+iVQ3xDwawibjCMDPXb/6+U8//LL4"
    "6eP33/w4t6yTYjJfc+w3yP5AmcMvzDk5VFYA4wDUdJe6QhPcdRqT2zzgCmVlv2r7gR3RHqClwhbuPx84j/fousvKvN8NIzpguq4J"
    "RP47S8cVfabVuJKDOMew0DHK3hQda5A9m5cb91+HRXtOPxQe56pYmcem0pjXBaGw5Ipyvy23Y0KatyMuHDb8MOQge967MSGoo8J+"
    "yAGDzjHfZlfWCs+lCZt2kLKr1SNHs3yEPPmuj3ZesIfXh0SNQ0j8NsD6XFGrN0/bM8Iukn/wVe1X90GuXATSLVcIws3Tmn9yZM4x"
    "Zepgrg4C5fnAYfk+dmftwg3P1f1Qv+NGST1W/36zXLzXVKEZoGWXedZnGQ8I+pQeGKGzrikWW4zNpmrF52TaCxm4hJSrRmQdSxZV"
    "Ve7HmrILMYjaRMg+6NwuqT/Tt4+f5QPao65+Die11ejYEFZmT1xEprYC0A9wz229o6YGNe2scY6kbo1bzxoPcyDFxB1SqBV3UXOu"
    "Z0+/9xuf0pn7BB/TbJSaY5QV1+AqgUwKxZkaoEBiddni+UvJXA5HKkGiNJ1M1y06RfkVTltPwolhgqf0/hg9pE2Uhrv6gi8aZ3aF"
    "pmNNVRWfhRfFBdVgoskYtK4hwRTLwhhDVsqabXqTRTiHPsbVCBBzItecRKtaCE5Hy2TxSEZnktyBGMyjowmNDCxLZXWzHqMtlsTF"
    "t8lheEr8GZ0IzhZLnTg5OgnbBtKdgGSjO8G2KjRX0M9VklOxSMkLnbCFvJckfaihgrmzr6Y6o4VMIVeVciaKTrwu+DsD6e3KcvnC"
    "2OLnRtzcCNdXGXHTkQsD3Y+i3TEiSUkbPbeQDLHG6kMKqRXhSBulJddKglB2jls7GfAlH84GL1pO3FY7vLqH7vGQ4e0ZCD9MS/aX"
    "O4TVze0g9CSKXPhYOBhOGS2FfMzBSI9/SqvOGaN1VoZy0BDSyQqhg0/c19UWCO76LpFWYzjG3Oi/F9gwA2lmWDHjrpO+eh9d7Zz1"
    "SSQrQawAcZrAENLL6mrzuqhIqUJw5YS1J5BIRvK26ncKSXtPGp1mnpF8k7bdqIw4sikZq0KqwtZmpMotW+6fjv+5QtHnGozhsMaW"
    "LEG6qVxdzA26V9H7dHE861s5Q6/jVJltGA/km7Brh8h5k11MIibrrK9Qzo6sS7U431LRjc+5WxAJnKgt1Dlll7MpIHbFklJo79/Q"
    "8LR77FUFnqedBgP59rbjEcoBcmbg6aCSAJQzLkF4cd9z3ZTzRdVoDaChCdjMxZGXzTZZILQh1QqsxPg1TqMeE/JVFDnnRukpNl3S"
    "esiQiUKKoKQwIeN/vlLUpblqhaagC2MO6xOIZXQxnPhOhZp3NSbDzfXeBY8dHj2f0eQXO/Re6LSbWqszfo9hLWb4ofbYg4KzIssc"
    "oZwTTCuQX9smfJHZeZmkrhk2Ss7AeNWEKDjxF4aXC0Ahwr8+DOJIJuIZIg2TPO1DG+F/VhyzLEsA+C/RZu0UtADXnNZFNsBW6FYg"
    "qyBErckBhsASDo0rFHBnQXqL46Lp0PZZ2Vr/1vLmzmchzFrfcz7QMeKbYLDBwlZUfSpOS9XYjaGigSgGMoBR4qD2ocSSVjkHjmlX"
    "xrRSrHBK5P9c5Jct8vn1m3BPj3F/1Pd3kV55WaRuQrmmYOqESLVZznyPOmcLrWoNbAZtSarAfSPxFl94F/v8/MnY67j7LPKddNvv"
    "RVtyKjQlQyqBhOfyDC6B2YvubEOZaxK4nrJxyipXFYf1Nsvhunh9QcTkmXOG4ZHPniOMQewSVq7HPjSqAQp5h8fP1ZeqpIlWwlgU"
    "TsSQHAnI7VJNasBigWAjcgNKf1Gk5xx/iHOPjja26bcOcT72I1UJUJe0Ndwn3gD51RI4UhBWai5EEjIHz5+FxFySTrDMgWM4mLWz"
    "dy8KmzwmO24eZ4eCgI+euSsot/u8aHRXrscnVt5YyqQUmKICyQvHaDRxz4ASQo4GXKKjTMKIZITxEeamA+LSXCqk2gvp/HUTgmed"
    "R41Wjmq6WvZYMmIHxuF669YBc0bLXRLImqKy0JVjZ2SsGYSRCrZPhiXp0iuWboYXdlJGTHPmh3OMMJJq4kRu5JXA5ZmDEc3YRNQ0"
    "rOmorRIA6SVGaqBZzAliuBUZLacEGukKoFQmX/Ub1CGZip/rp3Hy3HCcA7SETlngiSHvKAMAcAp+8qH4BoXvrbQyw1CTxpE0iYyo"
    "Dbablq46lektm4SORdfOh2kMc5t16jnCHaUJe9nm4EwIujppsDqp8ZQTTPpWVQH+0VhCLjsnM2lGQHzIUAGpylsF9s9VhL8Pk+r8"
    "0f2sSqjDek2aYKOCTphESVBeqjjXuKNdspojyiFqTbZYMlxOkDACWyqG0EhyHboYGv4T5u3W6cKcw8uDaN52gV9mGg8rM3niP65M"
    "jdj6SggHiAkD19WiIfRSxHJorbwWXhVOhqiQESlCGEKTlpgr5BNZlb72DnoZlJwJ3M4Epw/R15A30rRqNYytoKBTUjWeLAfWRdhZ"
    "1mqR+DBWJWcclChY3hqysLsD+/tfoiC4nuvYsGH/+mq5Wy0LvT4iezLW6v18i6c9i+NyzGrONtZpoqS5MTZ3Yc+RD+8D2dSEsJlz"
    "l3zExuOWBan5kgLwq4dggSlFQcXgL8rlOeio8fDman2/Wg1vL0I+xxtyPUv6PBNO1FNsRtDNaGwKUWA0Ch+l8851jUgSdGcsXJuy"
    "ukzB6trA3CY2BXldYYqCz1VJQIfevBLEz6zJ83UcNHMCH88a+BNxTKPgsDX5BnPJuAzSl+AENe5FpoPIxopsSVXiuitcyA1AUzAU"
    "91ytBZZho5eT/Pru7vaqrJZ9MOwlKvL3swBzNOvLHcmnj+XmxLENHHA6Um3kAABSbSJQj3YxalG5toQOMWBHRUdcO88AA5Ui8M5Q"
    "VLDHlLDWBBkwO/1+5te/pf12LmpwWI053TeHaDCfIxsQwnMPG22KKdoDhgqod2tt42Oa4pJtpUkP0ahNkqYC/ehAob0qkurlqSIz"
    "sNDcwOGpEMuBmBPVAMYySiGUoAPXF3OA+ZqcTyJxRekqhTGwtzJAI8SYK1DIMUSY1w76B7ZaLOZFNHzD+iEwjxc396u7ZZco9dCY"
    "/XYDiLWvE+S5fF3IwReu8FLIyqBJyqqa1lw5qhFgsy8tWOdljga2dAawJkDqANN6/hwP8d7NGCl1uqf0fgq/pe0Ns8S2yxm43ezS"
    "ap8Dz+3bvE5GVl3YB6pZvSsYzFzfhoQio8DuuBQ4jZszuqs3BmvJ9bi7grnnyDQ+h9y3uj8YO0C2vtP9uPGyj8FUhmiGMhvsIppc"
    "OSNfs89Oc5EyEbIQMmeYJMU4SMOAy8pY6NGX9ZA63/zs03Zzf/v0Q2iF600dp/o08+d+PVTiGDb2KmUJY2TAujv20gw37a7YZ7c7"
    "2lnpeAelx+Wvxwog98t6Ju/yZCNzC/GwhNzgOOE9cw0L9qZNzTlSsazud3zjPfM83O4wTdnsmejIV3ouOlv/9Qy7Tmya/ppacHrU"
    "ocVR0o4ODKcYDm5KkIZrXud+IQCa+x/nHEZOpB6uP/y4FuLRiLtrsMin69t7Di7abVb3+4ByIRdryCwuGH54x4M7KSb+r48u/32z"
    "uekv6gPK9df4/n3N84N7mEU3dqT7wcppYbt5dRbXb8vdAS2vv+RhwroLG+cuk6wq1h3X8p5bEMh/O/5037NG+EWlNa4N0+oMfNZk"
    "n/Y3i1iN5QY8ti7XG05l7U5RVLenPm05jatXX1qKB25rsGE7496KTu/1A+SRAVIcjlDc2gsb7hN20WkqS9dF4q97NuCNt+BdNDwG"
    "W6s37K24S+uumjyVrp9NP4/lXX8PFbgfQhJYsf1Z1qcuLGGb6vK+Jw/gaD8IFnSX/drxN+vt7T6maZI7980IVZatcAgyhGkpiY/A"
    "pIbwr7kFjhGH/eGpGWGBcIp33KCgOq0ga6G+XlRD/hpC4K9P7LzpRtR3XV2BwwJHQ9vpk1Wf5+iYpzVrT3Zl2td6M6ylldQJ6CSE"
    "wBC9Stug312LQnqlYIxVKEjYEpQzZRUyR3LrwO6dN4k7PatTLEBd4pYlnToZCnY/0xtT3fIOikTv6XxSZ0xJ1zM5lTPX6LyYfbKK"
    "UAy/Hub6PKlkoghwK7VgAoBn8JlSCRJs7bgDSoagVDq56HOWKQplAX1S7cpJcxib1Oai+ukT2Ucj7EpJFuc898HAc5D1wnOidmBb"
    "X9YgqDWZBdChyi7lqpuCGZKq9Fbm4tXblc65wOn97iFZM+oYDORzjYvP2ypkiF1jVWH48NmorG1u3pZWCmG3eusrF690GKZr4uqL"
    "HEr9hpWHLnLczziunEeoqby00fTyjgsbV1dTyElGTZBjBfYpuzlL9EZa77wusElAP9eMkT4IDXu35GgvKVN2vkz/SRfz/MTBtyuF"
    "MdS+6KMvWL+PRD2B2kZXcuZSmRASxmMDCmVgoShnRWykwX8F+tJmKU2G3rS6CpiDLoVCxWddyyXRAhlIqpPO/Yur/s8CWPz67oml"
    "sn99tdre7+k66trBeOiosAMhdjPQ70CLKZC67wPhnIVAUqVxNyvvO46DwDQFktM3vACFpNXckiaHqF1WUnhJOtkYLgkqO2b3zgHx"
    "p2B4N8dZMHs8UMaSkmsuCu0bZtMsFe4uw4XruTI2eZj7EXvLaAhxQTrEwq20jFTkqO9qfGIxzjzjBMIfj+pkpORyqiZaDhRrGWay"
    "baLUKBtZ17imETQJnkhzcTvNB+PWSeJuarDrX9Zg/jjjvWpV3tA4Goh3wvoZ/TYNKDgUH5XCUmZTfWoQ3dVja0cbU2oWUjL1PvkQ"
    "lWgqpMRE5rr51f+r8+9Z+230L0NH8bPnpJ0Q3heQmYoJRXDbPR9jgxCTUJfGRWstVe7URTAHEjZwuyRz5iUCZ9JOHWZ63AQd11FA"
    "FEMAOauzjq1UWDAtkeC+TlJhnjBcSs0121g507VmdmJJa4IijrB/2QaYv46vtsIHIpyxtUfbzlklquHWicJXrlamCWsshbFZARTZ"
    "pi0sGQlpzbmosOlEUKFFBRjqzSWLPQT5XEKI13kcBjrMcieMQBG2Wg2RI7dq9EJnJaxhEU4lhiSNVo1TeihRKVVwe/pEZKsRKiuV"
    "a/4dU2OW/2Ug2ZRbZTSQIsnEZ761taKjy03k6qwTHiBGyJawWxofR2nlNJe9bCwbCiwqguGixNcqG3VeCb21tJ0joMJI4MFQvaby"
    "6y1b7WOEpXWBJDcgyQGsJbwQgEKOSraGm1qGZpQu2VVywooM2NSyAIljdMrnKt6xCeTobzlwtDwyree53EZVE2BXkFPBQq06abnc"
    "q4clVo1TyTWpOLIa0COrwA0DvE0kIXosQLV28ZImtTNQ8PmGbnN26XmX5MnFf0bKKZ/kuA9z4Swc0jIBpglXXVAaKNt4CCqjJFsh"
    "4J0smtds2CZJCuobnMLRjUa/KwUvJN0UYea7cp+QcMprO/YGy0B23KSFOP4TNqFX2FCRcyacBI7zkUxR3PWWaoXl62xLrsYCABGB"
    "ne2/PxqedYc/IfJZx/c+eAVIUgMfV0+cXATqBq4o0jiFKDXu2sjpsZwIZ0rVBpi7KgXhJzkMrpiXUfqIhL8cck7u64EMJxz7o4el"
    "mUA1M+8U0WLgutfZF9tsgKFYVZKapJIRANvD7ILtWIqzgUOoMNDY18eEPxLowzOfPW8YYbPWueSSlA0cveCKr5DPMjfXSmwxFcyK"
    "cqKUhY8twxSKXAwzwmqCmXSJ+T5TCffPf+4gZC8muVF4g4ppLeE/Lq0PaAeRmFlfau73ZwS0K3Z+DhrDPVXZWq5SKZ/K7wHYzTsX"
    "68kyefQzOmQaVpQabLygTZHcviU7k4TvbKHCfj0O6y3gTuEUiarwofc6hAzYkS841ml8fPD09dUfhldPdusskl1Ei5Mto0Z3jTG+"
    "yAKO8NwcnHsxAJNY7FwRM5eo1800I2HnpgiSApgo8HYyKuqQXHxp37f1EKZ81Q/eHf3w6peuTcePIM7Hzou+2c6FaifTgGfVj51b"
    "qmx0d5KFPiw5SQF8H7gxuawWVIzCBMEKFjIslihTgoRoydguyCcAvjruFH9R5Ow7E+5R+voLafimhSrPVPKdcdhyvrTfmc5qjsM7"
    "Rhbori3LcAx/4tLVd/j3sCfLiWH7fgTdZ2Pr7rll3+zRqnZb6lJTZgy56pdklL274VTyK1aiPlvnb9xhissuc44LieCFqcWxVwJQ"
    "n1tYFy99sxBVfAIZQzEOCEqrWkxNQFo569/tDjtTVPfYBuwJB/74jSsU/7YbE9n6JC/gWi7T8BC1BvSeANaLcLoVn6rjjFjIHVOi"
    "dk4V5YWtQP2pGsvJFgpozAKqehjdMDcviZm++3JLDy+u8HzjJ4fkGNNOz5Rv3D9+TCRS0tYVSzIYw/W4Q7DZuJISh3kr7iZknNPO"
    "Q0fXrFQsAdYJN7h6TWTpq0oPz9AyhsNLx9mb2yfF/Ef7LITgWxLFJB8x5WgNwTyLsubIfRcA2ryCPaaaKpl91rk6WSmAGIA09TWn"
    "32+e7tLPem5JzhGguMLtwQPYtWqy0VVgVq4Exo1nMx/UWuVCazZx1rcqQhvNnRWlSKWGVl+ULLSZ8IT0rqC77X3nYzvddmSi4vbZ"
    "igAzC2W9R33q98kBeG0RqovyCCxY8ObL3fXYpqXfqeXL07gSKQ2wbuMyclkU16zTxWvAfut8MBFCJsnoZE5gKlliJhjwQMeVc3lE"
    "eHUqwTHl8HXLqpwsyX5K7p3L4bFgjydyse8g8lE8FmsVmr8SdDg3Cs4gayHLXZMkQR2B6MDLquoofS26KNWwGrkoImkDcVfh90kY"
    "OFOAvZ8iWPnJoNvNbtnX/n08SV+hurJUxbpgYI46I9l7C2wMceZtLUIGCPAUGd3InH2oLacqqsY1a/OrdNeMYvKTiYnnl3Kgx5yq"
    "yaMfRQoN87kZyG2buGhCdYKTlyOHzcN+Cp47b0YvK6ci+lBs8yE0nWCOE6X/QNk7r07WeqPq4Rbq+hHGf77WTyy6gSsu/NoolCF7"
    "C3ZIqKJLamET2uJNBChNVKQM2DK6WZtEUwns0sAYCaBAed+wrd44zf2rlBvoCDZdU3zfY054D4hTAOqlzCpSUNU4Mr5yqY0kTXRJ"
    "CQNsRMpmDmJoqvGJkgVJXXnLWL4LwtEmK8P3szd2f5t1D5TYGm776gdaZ68zFDtBC1tu5JgzxGqE1JCAuWQDJ/xBjRunuMppqdYH"
    "J62nIEJ0X6XXXD+TqVaq40G70DrVbMl253p4/pr4YaOEBEzgYk7fSS2LJqASCmw9QHuDobBqq0pvt4pPA8gnm5McbSX8/Tf/9N23"
    "k9f/5+Kbn77943d/+Tgxas3hekB/y852vXt2yOKcGDEiDMTVsvzat4g5iD0XlQ8BA4yDmLgORoR9JCsXm65doJ22MouoG3HIXcq5"
    "BVC7QXQI8FBrL7KTTrUpPh4pfq6Y9OlWw6dX5ffRhLhf5F+++8M33/7ywnbCpxxkQ1FJ4kx7ig2AqaYMXCgybP8Aq7cE4AePrcSB"
    "OrFIJWEIAqhHo3SV4IZAJL+S++d4jQlwcpcv0S/mPMfQGTiyu10t76Y8tGccmlPHArg9N4Pol2VeH4t9N7VmhdK6Bd8UVFBoNhvR"
    "8MaGSIJqsoV0wj2FTDH7Bj5JOSiXjSmhdkJ6dk3EYx3ROsw31Th4qtnGfhJWeCGBT2PQuUovo8nNJ2EBQFTKlgvaB5GscRXz1MHK"
    "6gIf60IfQ8T8Tso/zsWzZy26M47ofRqqNdUYV0AOColr1jWncooeuzLZGk3TMToHACd0tM0BxlghodRSqLYH9pfRo+IpbtLq4dXV"
    "Pz775Lt118rxB+CqEYK9cXGjF5WzfG0CyKzs/WhD//FAvAWwJlbvIdgPa1EDFKLJSSQtvOTCtjY62KrcBrtowTGtsL8kZ3FlHw2p"
    "iCUWupRwgUTdN2O41Dl+14nYvj/TuRU5JPx0TafoxaBGf9tsf93dPoQoJO0FN3ZJ3M3SWpWcSrVRq7L5yNkJFRaGC7KE5hloeuDQ"
    "mI2ENLClFnWx6XEUWT7L5BuzkqeOCvqZTbX5GRreBKkh+0VxJCF1dZIc1948eV+5fwz3IRfBWeAlDmnwEnI7Ju+ocgGNS4qI7Vf9"
    "fNTPe1Syfc8UrYHY0ydrY3CVDTlwXcjGrh2tgnVKQuRVwycwrkYmrSfOxWoGgD9iETVMtyI57Ly9uhj29NHqyyXUTOfC/PZbA1Hn"
    "nCcOpG25AFcIKR20SZHcGgj2rsAGBctyxbuSZOkiOgqYWlmtyUsdIdwwNsY3aLd+zjMwPQJA+DNmyUXSeuLsXtG08Vg/329++v6H"
    "nxYf//ztH7/58y8L7j348wUn6uca6C66MX2z8cG6750+++O8g4Wce0sn9q6Ca5iEmPeibFPrMtL+eg9dfne+1Pf/+//GGPJV"
)

_PROFILE_IMPORT_INDEX_SHA256="2ae79babd94c27329ddedd5df22f9876584d5a0f65302ee32f4b2fb97633cdcc"


def _profile_import_memo(root):
    memo=reader_parsed_imports()
    # Only interpreter versions on which the complete observation was
    # independently generated/compared. Other versions parse normally.
    if (sys.implementation.name!="cpython" or
            tuple(sys.version_info[:3]) not in ((3,12,16),(3,13,5))):
        return memo
    # This constant is shipped with this trusted code. No disk/env/HTTP
    # input can supply or replace it. Exact file hash guards every hit.
    try:
        raw=zlib.decompress(base64.b64decode(_PROFILE_IMPORT_INDEX,validate=True))
        if hashlib.sha256(raw).hexdigest()!=_PROFILE_IMPORT_INDEX_SHA256:
            return memo
        index=json.loads(raw)
    except (ValueError,TypeError,zlib.error):
        return memo
    for relative,(sha,names) in index.items():
        memo.setdefault(root/relative,(sha,tuple(names)))
    return memo



@functools.lru_cache(maxsize=1)
def _code_contract():
    api_file=pathlib.Path(__file__).with_name("v113_local_web_api.py")
    return _profile_module_dependency_fingerprint([__file__,api_file],
        parsed_imports=_profile_import_memo(api_file.resolve().parent))

def profile_data_fingerprints(user,*,independent_334=False,
        independent_target_level=False,source_first_stage=False,
        current_season_product=False,source_catalog_path=None,
        _source_catalog_fingerprint=None,_pure_catalog_snapshot=None):
    character=user.get("character") if type(user) is dict else None
    key=((character.get("class"),character.get("spec"))
         if type(character) is dict else None)
    data={}
    pure_mode=bool(key is not None and
        (key in bootstrap.PURE_PRODUCT_SPECS or independent_334 or
         independent_target_level or source_first_stage or current_season_product))
    catalog=None
    if pure_mode:
        # Decode and fingerprint the very same bytes, not two separate reads.
        path=_data_path(bootstrap.pure.DEFAULT_CATALOG)
        if _pure_catalog_snapshot is None:
            raw=path.read_bytes()
            fingerprint=_fingerprint(raw)
        else:
            # v106 owns its base catalog SHA and passes the exact read
            # within this call; standalone stage calls remain independent.
            if _pure_catalog_snapshot["path"]!=path.resolve():
                raise engine.StageExecutionBlocked("V218_PROFILE_DATA_INPUT_MISSING")
            raw=_pure_catalog_snapshot["raw"]
            fingerprint=dict(_pure_catalog_snapshot["value"])
        catalog=bootstrap.pure.validate_season(json.loads(raw.decode("utf8")))
        data["pure_season_catalog"]=fingerprint
    source_free=bool(pure_mode and catalog is not None and
                     "/".join(key) in catalog["specializations"])
    if source_first_stage or (
            current_season_product and source_catalog_path is None):
        # Legacy packaged source only. v212-installed profiles are bound to
        # their EXACT new-season v213 catalog and installed receipt by v106,
        # so never read old season gear/tier/budget files as dependencies.
        data["season_gear"]=_sha_file(bootstrap.source_first.gear.DEFAULT)
        data["season_tier"]=_sha_file(bootstrap.source_first.TIER_PATH)
        data["season_budget"]=_sha_file(bootstrap.source_first.BUDGET_PATH)
    if source_catalog_path is not None:
        path=_data_path(source_catalog_path)
        if _source_catalog_fingerprint is None:
            data["v213_source_catalog"]=_sha_file(path)
        else:
            # Private v106 call-local result of the original verified read.
            # No global cache or path/mtime-based shortcut. Other callers
            # still read the file independently, as does v096 source replay.
            if _source_catalog_fingerprint["path"]!=path.resolve():
                raise engine.StageExecutionBlocked("V218_PROFILE_DATA_INPUT_MISSING")
            data["v213_source_catalog"]=dict(_source_catalog_fingerprint["value"])
    if not source_free and key is not None:
        entry=next((row for row in bootstrap.common.metadata.SOURCE_BACKED
                    if row.key==key),None)
        if entry is not None:
            data["legacy_profile_fixture"]=_sha_file(
                bootstrap.common.FIXTURES/entry.source_fixture)
    return {name:data[name] for name in sorted(data)}

def session_identity(user,*,independent_334=False,independent_target_level=False,
        source_first_stage=False,current_season_product=False,source_catalog_path=None,
        _source_catalog_fingerprint=None,_pure_catalog_snapshot=None):
    code=_code_contract()
    payload={"schema":SCHEMA,"stage_id":STAGE_ID,"stage_version":STAGE_VERSION,
        "code_sha256":code["sha256"],"code_module_count":code["module_count"],
        "data_fingerprints":profile_data_fingerprints(
            user,independent_334=independent_334,
            independent_target_level=independent_target_level,
            source_first_stage=source_first_stage,
            current_season_product=current_season_product,
            source_catalog_path=source_catalog_path,
            _source_catalog_fingerprint=_source_catalog_fingerprint,
            _pure_catalog_snapshot=_pure_catalog_snapshot),
        "mode":{"independent_334":bool(independent_334),
                "independent_target_level":bool(independent_target_level),
                "source_first_stage":bool(source_first_stage),
                "current_season_product":bool(current_season_product)}}
    return {**payload,"identity_sha256":
            engine.digest(engine.canonical(payload).encode("utf8"))}

def _inputs(identity):
    return {"session_identity_sha256":
            engine.digest(engine.canonical(identity).encode("utf8")),
            "profile_stage_identity_sha256":
            identity["profile_stage"]["identity_sha256"]}

def _validate(paths,user):
    try:
        manifest=json.loads(paths["manifest"].read_text(encoding="utf8"))
        json.loads(paths["scenario"].read_text(encoding="utf8"))
        json.loads(paths["fillers"].read_text(encoding="utf8"))
        bootstrap_result=json.loads(paths["bootstrap_result"].read_text(encoding="utf8"))
        if (type(manifest) is not dict or type(bootstrap_result) is not dict or
            bootstrap_result.get("schema")!=bootstrap.SCHEMA or
            bootstrap_result.get("generated_manifest")!=str(paths["manifest"])):
            return False
        plan=bootstrap.entry.run_manifest(paths["manifest"],plan_only=True)
        character=user.get("character")
        if type(character) is dict:
            if plan.get("class")!=character.get("class") or plan.get("spec")!=character.get("spec"):
                return False
        return True
    except Exception:return False

def current_season_approved_optional_choices(installed_environment=None,*,installed_path=None,
                                             optional_registry=None):
    """Read from the ONE installed v212 season registry; no v108 promotion.

    The caller provides the already validated v212 document, never a
    browser-submitted token list. Historical installs with no registry retain
    exactly the old source_default/disabled behavior and identity.
    """
    if installed_environment is None:
        return _optional_choices_from_verified_registry(None)
    # Independent callers still authenticate the installed identity.
    installed_manifest.verify_fresh_installed_environment(
        installed_environment)
    from v995_optional_consumable_refresh import effective_registry
    optional=(optional_registry if optional_registry is not None else
              effective_registry(installed_path,installed_environment))
    return _optional_choices_from_verified_registry(optional)


def _optional_choices_from_verified_registry(optional):
    """Pure projection of an already authenticated registry, never admission."""
    choices={name:["source_default"] for name in
             ("food","potion","augmentation")}
    if optional is not None:
        for name in choices:
            choices[name].extend(
                row["simc_token"] for row in
                optional["categories"][name]["options"])
    return choices


def _verified_fresh_season_consumables(user,installed_environment=None,*,installed_path=None):
    """Forward actual user F/O-safe optional SimC tokens, not old J/F budgets.

    The source-v212 installed flask and physical gems remain authoritative.
    Optional food/potion/augmentation effects are native SimC assignments.
    Unadmitted module/alternate flask/diamond choices must not disappear
    silently from a runnable web plan.
    """
    chosen=user.get(bootstrap.CONSUME_FIELD)
    if chosen is None:
        return None
    bootstrap.need(type(chosen) is dict and
                   set(chosen)==bootstrap.consumer.CHOICE_FIELDS,
                   "FRESH_SEASON_USER_CONSUMABLE_FIELDS_INVALID")
    bootstrap.need(chosen["flask"]=="source_default" and
                   chosen["diamond_id"]==0 and
                   chosen["omnium_talents"]=="source_default",
                   "FRESH_SEASON_FLASK_DIAMOND_OR_MODULE_NOT_ADMITTED")
    approved=current_season_approved_optional_choices(installed_environment,
                                                       installed_path=installed_path)
    optional={}
    for name in ("food","potion","augmentation"):
        token=chosen[name]
        # v108.SUPPORTED documents historical SimC spelling, NOT
        # admission of a current-season physical item/effect/use condition.
        # Both the visible UI and direct API must use the same owner.
        bootstrap.need(
            type(token) is str and
            (token in approved[name] or token=="disabled"),
            "FRESH_SEASON_OPTIONAL_CONSUMABLE_NOT_INSTALLED:"+name)
        token="disabled" if token=="source_default" else token
        optional[name]=token
    return optional


def build_or_reuse(*,user,session_folder,binary,revision,static_cache,
        independent_334=False,independent_target_level=False,
        current_season_product=False,source_catalog_path=None,
        verified_fresh_environment_result=None):
    # v433 can compose selected user profile + G/L with v432 without a
    # runtime manifest. Until v096 validates that *revised* B and cache
    # identity, do not let the web stage mistake the unadmitted preview
    # for a runnable fresh v212 user session. Existing v208 static-L
    # hydration remains a separate, unchanged explicit Start owner.
    if verified_fresh_environment_result is not None and (
            user["special_items"] or user["embellishments"]):
        raise engine.StageExecutionBlocked(
            "V218_FRESH_B8_SELECTED_PROFILE_BUDGET_NOT_RUNTIME_ADMITTED")
    folder=pathlib.Path(session_folder).expanduser().resolve()
    generated=folder/"generated"
    generated.mkdir(parents=True,exist_ok=True)
    identity_path=folder/"V106_SESSION_IDENTITY.json"
    if not identity_path.is_file() or identity_path.is_symlink():
        raise engine.StageExecutionBlocked("V218_SESSION_IDENTITY_MISSING")
    try:identity=json.loads(identity_path.read_text(encoding="utf8"))
    except (OSError,ValueError,TypeError) as exc:
        raise engine.StageExecutionBlocked("V218_SESSION_IDENTITY_INVALID") from exc
    if type(identity) is not dict or type(identity.get("profile_stage")) is not dict:
        raise engine.StageExecutionBlocked("V218_PROFILE_STAGE_IDENTITY_MISSING")
    paths={name:generated/relative for name,relative in OUTPUTS.items()}
    def execute():
        if verified_fresh_environment_result is not None:
            if not current_season_product:
                raise engine.StageExecutionBlocked(
                    "V218_FRESH_INSTALLED_PROFILE_MODE_MISMATCH")
            # The ordinary installed route may consume the exact immutable
            # static snapshot already bound by v106, but not a changed path.
            if static_cache is not None:
                with pathlib.Path(static_cache).open("rb") as source:
                    observed=hashlib.file_digest(source,"sha256").hexdigest()
                if observed!=identity.get("static_cache_sha256"):
                    raise engine.StageExecutionBlocked("V218_FRESH_STATIC_CACHE_IDENTITY_DRIFT")
            elif identity.get("static_cache_sha256") is not None:
                raise engine.StageExecutionBlocked("V218_FRESH_STATIC_CACHE_IDENTITY_DRIFT")
            # No extra manifest I/O or new admission gate for a BASE run.
            # An actual selected optional effect must match the exact
            # installed source, also checked by v113 before costly Native.
            chosen=user.get(bootstrap.CONSUME_FIELD) or {}
            selected_optional=any(chosen.get(name) not in
                (None,"source_default","disabled")
                for name in ("food","potion","augmentation"))
            installed_doc=None
            installed_path=None
            if selected_optional:
                install=verified_fresh_environment_result.get(
                    "source_compilation",{}).get(
                        "verified_environment_install")
                if type(install) is not dict:
                    raise engine.StageExecutionBlocked(
                        "FRESH_OPTIONAL_INSTALLED_SEASON_MISSING")
                installed_path=pathlib.Path(install["stage_output_path"])
                installed_doc,_=installed_manifest.read_json(installed_path)
                installed_manifest.verify_fresh_installed_environment(installed_doc)
            result=bootstrap.run_from_verified_environment_build(
                user,generated,binary,revision,
                environment_result=verified_fresh_environment_result,
                season_controls=_verified_fresh_season_consumables(
                    user,installed_environment=installed_doc,installed_path=installed_path),
                execute=False,
                **({"plain_static_cache_path":static_cache} if static_cache is not None else {}))
        else:
            result=bootstrap.build(user,generated,binary,revision,static_cache,
                independent_334=independent_334,
                independent_target_level=independent_target_level,
                current_season_product=current_season_product,
                source_catalog_path=(source_catalog_path if current_season_product else None))
        encoded=json.dumps(result,sort_keys=True,ensure_ascii=False,
                           indent=2,allow_nan=False)+"\n"
        bootstrap.put_once(paths["bootstrap_result"],encoded)
        return result
    result=engine.execute_stage(root=generated,stage_id=STAGE_ID,
        stage_version=STAGE_VERSION,inputs=_inputs(identity),outputs=OUTPUTS,
        execute=execute,validate=lambda output_paths:_validate(output_paths,user))
    bootstrap_result=(result["result"] if result["result"] is not None else
        json.loads(paths["bootstrap_result"].read_text(encoding="utf8")))
    summary={"schema":SCHEMA,"stage_id":STAGE_ID,"status":result["status"],
        "executed":result["executed"],"reused":result["reused"],
        "recovered":result["recovered"],"input_fingerprint":result["input_fingerprint"],
        "receipt_sha256":result["receipt_sha256"],"output_count":result["output_count"],
        "output_bytes":result["output_bytes"],"receipt_writes":result["receipt_writes"],
        "native_calls":0,"network_calls":0,"cache_mutations":0}
    return bootstrap_result,summary

def verify_existing(session_folder,identity):
    if type(identity) is not dict or type(identity.get("profile_stage")) is not dict:
        raise engine.StageExecutionBlocked("V218_PROFILE_STAGE_IDENTITY_MISSING")
    folder=pathlib.Path(session_folder).expanduser().resolve()
    return engine.verify_stage(root=folder/"generated",stage_id=STAGE_ID,
        stage_version=STAGE_VERSION,inputs=_inputs(identity),outputs=OUTPUTS)
