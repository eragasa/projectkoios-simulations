"""Two spatial points with opposite channel populations and interleaved energies."""

from projectkoios.integrations.quantumespresso.qexsd.records import QexsdSource

from .qexsd_fixtures import CONTROLLED_QEXSD_250521, QEXSD_FIXTURES

LSDA = (
    b"<lsda>true</lsda><noncolin>false</noncolin><spinorbit>false</spinorbit>"
    b"<nbnd_up>3</nbnd_up><nbnd_dw>3</nbnd_dw>"
)
SPINOR = b"<lsda>false</lsda><noncolin>true</noncolin><nbnd>6</nbnd>"
ROWS = (
    b"<ks_energies><k_point weight='0.25'>0 0 0</k_point>"
    b"<eigenvalues size='6'>-5 1 8 -4 3 7</eigenvalues>"
    b"<occupations size='6'>1 1 0 1 0 0</occupations></ks_energies>"
    b"<ks_energies><k_point weight='0.75'>0.5 0 0</k_point>"
    b"<eigenvalues size='6'>-3 4 6 -2 0 9</eigenvalues>"
    b"<occupations size='6'>1 0 0 1 1 0</occupations></ks_energies>"
)


def spectral_source(*, declarations: bytes = LSDA, rows: bytes = ROWS) -> QexsdSource:
    """Supply synthetic output fields with deliberately unrelated input settings.

    Parameters
    ----------
    declarations, rows
        Literal output spin/count fields and spatial rows, including faults.

    Returns
    -------
    QexsdSource
        Reduced XML with the maintained structure and no filesystem discovery.
    """
    prefix, _, tail = CONTROLLED_QEXSD_250521.partition(b"<band_structure>")
    _, _, suffix = tail.partition(b"</band_structure>")
    content = (
        prefix.replace(
            b"<output>",
            b"<input><bands><nbnd>17</nbnd></bands>"
            b"<spin><do_magnetization>false</do_magnetization></spin></input><output>",
        )
        + b"<band_structure>"
        + declarations
        + b"<nks>2</nks>"
        + rows
        + b"</band_structure>"
        + suffix
    )
    return QEXSD_FIXTURES.source(canonical_path="/controlled/spin.xml", content=content)
