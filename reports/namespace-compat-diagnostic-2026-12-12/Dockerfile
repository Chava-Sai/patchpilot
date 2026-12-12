FROM sha256:127f25fc5404cf32b905da05d16fbc232dd7c7a1af3e74ce2738c13419fd1893
COPY setuptools-80.8.0-py3-none-any.whl /tmp/setuptools-80.8.0-py3-none-any.whl
RUN /bin/bash -c "source /opt/miniconda3/bin/activate && conda activate testbed && python -m pip install --no-index --no-deps /tmp/setuptools-80.8.0-py3-none-any.whl && rm /tmp/setuptools-80.8.0-py3-none-any.whl"
