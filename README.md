[![CLLG schema](https://github.com/Biblissima-Textes-Global-Corpora/canonical-greekLit/actions/workflows/schema.yml/badge.svg)](https://github.com/Biblissima-Textes-Global-Corpora/canonical-greekLit/actions/workflows/schema.yml)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.596309.svg)](https://doi.org/10.5281/zenodo.596309)
[![Hook Coverage](https://ci.perseids.org/api/hook/v2.0/badges/PerseusDL/canonical-greekLit/coverage.svg)](https://ci.perseids.org/repo/PerseusDL/canonical-greekLit)
[![Hook Texts](https://ci.perseids.org/api/hook/v2.0/badges/PerseusDL/canonical-greekLit/texts.svg)](https://ci.perseids.org/repo/PerseusDL/canonical-greekLit)
[![Hook Metadata](https://ci.perseids.org/api/hook/v2.0/badges/PerseusDL/canonical-greekLit/metadata.svg)](https://ci.perseids.org/repo/PerseusDL/canonical-greekLit)
[![Total words](https://ci.perseids.org/api/hook/v2.0/badges/PerseusDL/canonical-greekLit/words.svg)](https://ci.perseids.org/repo/PerseusDL/canonical-greekLit)
[![Greek Words](https://ci.perseids.org/api/hook/v2.0/badges/PerseusDL/canonical-greekLit/words.svg?lang=grc)](https://ci.perseids.org/repo/PerseusDL/canonical-greekLit)


Canonical - Greek Literature
=========

This will be the base repo for all text and annotation data published in the PDL. Please note: this is a work in progress. Not all headers have been checked for accuracy. Changes may be made at any time to any files and data.

**Please [read the Wiki](https://github.com/PerseusDL/canonical-greekLit/wiki) for information on contacting us and submitting corrections, etc.**

Tufts University holds the overall copyright to the Perseus Digital Library; the materials therein 
(including all texts, translations, images, descriptions, drawings, etc.) are provided for the 
personal use of students, scholars, and the public. 

Materials within the Perseus DL have varying copyright status: please contact the project for more information 
about a specific component or object.  Copyright is protected by the copyright laws of the United States and 
the Universal Copyright Convention. 

Unless otherwise indicated, all contents of this repository are licensed under a 
Creative Commons Attribution-ShareAlike 4.0 International License. You must  offer Perseus
any modifications you make. Perseus provides credit for all accepted changes.

Biblissima
----------

This repository is the Biblissima fork of [PerseusDL/canonical-greekLit](https://github.com/PerseusDL/canonical-greekLit), which is never modified from here. It keeps the upstream files and adds what is needed to use them in the Biblissima corpora:

- `canonical-greekLit.xml`: a [Dapytains](https://github.com/distributed-text-services/MyDapytains) root catalog (authors > works > editions). Only the editions (in Greek or Latin) are listed, translations are left out. Nothing in `data/` is moved. The catalog is written by `scripts/build_collections.py` from `authors.tsv` (author registry: merged ids, French names, Wikidata and Biblissima ids) and from the upstream `__cts__.xml` files.
- `citeStructure`: the CTS `refsDecl/cRefPattern` declarations are converted to Dapytains `citeStructure` (`scripts/refs_to_citestructure.py`, header only). Where a section number cuts a paragraph (`<p rend="merge">` in a section `<div>`), the section is a `<milestone>` inside one paragraph (`scripts/merge_milestones.py`). `scripts/fix_structure.py` holds explicit repairs of upstream encoding errors.
- `schema/cllg-tei.rng` and `xsl/cllg-tei-fixup.xsl`: the CLLG TEI schema, and an XSLT that makes an edition valid against it without changing its text or its citations. It is not applied to `data/`, it is meant for a third-party pipeline:

      saxon -xsl:xsl/cllg-tei-fixup.xsl -s:data/tlg0012/tlg001/tlg0012.tlg001.perseus-grc2.xml -o:fixed.xml

  `pytest tests/` checks on a temporary copy of every edition of the catalog that the result is valid, that the text and the references are unchanged, and that a second pass changes nothing (`pip install saxonche lxml pytest dapytains==1.0.0rc5`).
- CI: HookTest on the catalog, `scripts/check_catalog.py` (registry, citeStructure, catalog freshness, every resource loads in Dapytains), and the schema tests.
- Upstream sync: every Monday (`.github/workflows/sync-upstream.yml`, or by hand with the `dry_run` option) the upstream is merged, everything derived is regenerated and a pull request is opened with a report, including what needs a human (new authors, files the scripts could not convert). Set a `SYNC_TOKEN` secret (a personal access token) so that CI also runs on that pull request.

# Installing on exist-db

- Install `ant`
- Run `ant` at the root of this repository.
- In the package manager of your existDB install, select your .xar file and upload it.
- You have now the Perseus Canonical Greek Lit installed in your repository.
