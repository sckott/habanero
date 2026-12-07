================================
habanero |version| documentation
================================

|pypi| |docs| |ghactions| |coverage|

Python client for the `Crossref API
<http://www.gbif.org/developer/summary>`_

Source on GitHub at `sckott/habanero <https://github.com/sckott/habanero>`_

Getting help
============

Having trouble? Or want to know how to get started?

* Try the :doc:`FAQ <../docs/faq>` -- it's got answers to some common questions.
* Looking for specific information? Try the :ref:`genindex`
* Report bugs with habanero in our `issue tracker`_.

.. _issue tracker: https://github.com/sckott/habanero/issues


Installation
============

.. toctree::
   :caption: Installation
   :hidden:

   intro/install

:doc:`intro/install`
    How to install habanero.


Docs
====

.. toctree::
   :caption: Docs
   :hidden:

   docs/faq
   docs/usecases

:doc:`docs/faq`
    Frequently asked questions.

:doc:`docs/usecases`
    Usecases for habanero.


Modules
=======

.. toctree::
   :caption: Modules
   :hidden:

   modules/intro
   modules/crossref
   modules/beta
   modules/worksquery
   modules/workscontainer
   modules/filters
   modules/counts
   modules/cn

:doc:`modules/intro`
    Introduction to habanero modules.

:doc:`modules/crossref`
    The crossref module: core Crossref APIs.

:doc:`modules/beta`
    The beta module: Crossref API routes still in beta.

:doc:`modules/worksquery`
    The WorksQuery class: querying works from Crossref.

:doc:`modules/workscontainer`
    The WorksContainer class: working with works :p

:doc:`modules/filters`
    The filters module: Filters details for use with Crossref module.

:doc:`modules/counts`
    The counts module: Crossref citation counts.

:doc:`modules/cn`
    The cn module: Crossref content negotation.


All the rest
============

.. toctree::
   :caption: All the rest
   :hidden:

   exceptions
   changelog_link
   contributors
   contributing
   conduct
   license

:doc:`exceptions`
    Exceptions.

:doc:`changelog_link`
    See what has changed in recent habanero versions.

:doc:`contributors`
    habanero contributors.

:doc:`contributing`
    Learn how to contribute to the habanero project.

:doc:`conduct`
    Expected behavior in this community. By participating in this project you agree to abide by its terms.

:doc:`license`
    The habanero license.

Indices and tables
------------------

* :ref:`genindex`
* :ref:`modindex`
* :ref:`search`


.. |pypi| image:: https://badge.fury.io/py/habanero.svg
    :target: https://badge.fury.io/py/habanero

.. |docs| image:: https://readthedocs.org/projects/habanero/badge/?version=latest
   :target: http://habanero.rtfd.org/

.. |ghactions| image:: https://github.com/sckott/habanero/workflows/Python/badge.svg
   :target: https://github.com/sckott/habanero/actions?query=workflow%3APython

.. |coverage| image:: https://codecov.io/gh/sckott/habanero/branch/main/graph/badge.svg?token=6RrgNAuQmR
   :target: https://codecov.io/gh/sckott/habanero
