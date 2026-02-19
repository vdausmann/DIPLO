DIPLO Documentation
===================

**Welcome to DIPLO** – Digital Plankton Observer. A visual workflow editor for microscopy image analysis and plankton classification.

Start here:

- **New to DIPLO?** → See `Getting Started <getting_started>`
- **Want to build workflows?** → Check `Usage & Guides <usage/index>`
- **Need node details?** → Read `Node Reference <nodes/index>`
- **Have custom models?** → See `DEVELOPER_GUIDE.md <../DEVELOPER_GUIDE.md>`

.. toctree::
   :maxdepth: 2
   :caption: Getting Started

   getting_started

.. toctree::
   :maxdepth: 2
   :caption: Usage Guides

   usage/source_tab
   usage/workflow_tab

.. toctree::
   :maxdepth: 2
   :caption: Node Reference

   nodes/index

Installation & Setup
====================

For installation instructions, see the `README.md <../README.md>`_.

Models
======

DIPLO uses two pre-trained deep learning models:

- **LUCYD Deconvolution** – Enhances microscopy images
  - Source: `Zenodo <https://doi.org/10.5281/zenodo.18699076>`_
  - Paper: `Chobola et al., MICCAI 2023 <https://doi.org/10.1007/978-3-031-43993-3_63>`_

- **ViT Classification** – Classifies detected objects
  - Source: `Hugging Face Hub <https://huggingface.co/Veit/diplo-vit-plankton>`_
  - Base: `google/vit-base-patch16-224 <https://huggingface.co/google/vit-base-patch16-224>`_

Models auto-download on first use and are cached locally.

Support
=======

- **Documentation Questions** → See respective guide sections
- **Technical Issues** → `GitHub Issues <https://github.com/vdausmann/DIPLO/issues>`_
- **Feature Requests** → `GitHub Discussions <https://github.com/vdausmann/DIPLO/discussions>`_

Citation
========

If you use DIPLO in your research, please cite the LUCYD paper and the ViT model:

.. code-block:: bibtex

   @InProceedings{10.1007/978-3-031-43993-3_63,
       author="Chobola, Tom{\'{a}}s and M{\"{u}}ller, Gesine and Dausmann, Veit and Theileis, Anton and Taucher, Jan and Huisken, Jan and Peng, Tingying",
       title="LUCYD: A Feature-Driven Richardson-Lucy Deconvolution Network",
       booktitle="Medical Image Computing and Computer Assisted Intervention -- MICCAI 2023",
       year="2023",
       doi="10.1007/978-3-031-43993-3_63"
   }

For custom models, see citation details in the `DEVELOPER_GUIDE.md <../DEVELOPER_GUIDE.md>`_.

