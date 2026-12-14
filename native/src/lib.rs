//! The CPython extension: `_plurimath_native` composes the facade and the
//! numeric engine transports under distinct names (each engine's own
//! python module serves its single-engine consumers). Parse semantics
//! stay in the engines; this crate only names the module the wheel
//! imports and moves bytes.

use pyo3::prelude::*;
use pyo3::types::PyBytes;
use pyo3::wrap_pyfunction;

#[pyfunction]
fn facade_abi_version() -> u32 {
    plurimath_facade::plurimath_facade_abi_version()
}

#[pyfunction]
fn facade_request_json<'py>(input: &'py Bound<'py, PyBytes>) -> PyResult<String> {
    Ok(plurimath_facade::request_json_as_string(input.as_bytes()))
}

#[pyfunction]
fn numeric_abi_version() -> u32 {
    plurimath_numeric::plurimath_numeric_abi_version()
}

#[pyfunction]
fn numeric_evaluate_json(input: &str) -> String {
    plurimath_numeric::evaluate_json(input)
}

#[pymodule]
fn _plurimath_native(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_wrapped(wrap_pyfunction!(facade_abi_version))?;
    module.add_wrapped(wrap_pyfunction!(facade_request_json))?;
    module.add_wrapped(wrap_pyfunction!(numeric_abi_version))?;
    module.add_wrapped(wrap_pyfunction!(numeric_evaluate_json))?;
    Ok(())
}
