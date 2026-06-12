# -*- coding: utf-8 -*-
"""
Compatibility shims.

factor_analyzer <= 0.5.1 calls sklearn's ``check_array(force_all_finite=...)``,
an argument scikit-learn 1.8 renamed to ``ensure_all_finite``.  The wrapper
below translates the old name so both library versions work.
"""

import inspect
import sys


def patch_factor_analyzer():
    """Make factor_analyzer work with scikit-learn >= 1.6. Call before use."""
    import sklearn.utils as sk_utils

    if "force_all_finite" in inspect.signature(sk_utils.check_array).parameters:
        return  # old sklearn -- nothing to do

    original = sk_utils.check_array
    if getattr(original, "_asa_patched", False):
        return

    def check_array(*args, **kwargs):
        if "force_all_finite" in kwargs:
            kwargs["ensure_all_finite"] = kwargs.pop("force_all_finite")
        return original(*args, **kwargs)

    check_array._asa_patched = True
    sk_utils.check_array = check_array

    # rebind inside any factor_analyzer modules already imported
    for name, module in list(sys.modules.items()):
        if name.startswith("factor_analyzer") and module is not None \
                and getattr(module, "check_array", None) is original:
            module.check_array = check_array
