# Downloading *scraftcam*

The *scraftcam* is written entirely in Python code and it both is cross
platform (e.g. Windows, macOS, Linux) and open source (MIT License).

From the command line:

<!-- This code has not been debugged yet. -->

* Using `pip`:
  ```bash
  # Not all Operating System preinstall pip with Python (e.g. Ubunutu)
  python3 -m pip install scraftcam
  ```
  
* Using `curl`:
  ```bash
  curl -LO $(curl -s https://pypi.org | jq -r '[.urls[] | \
    select(.packagetype=="bdist_wheel")][0].url')

  ```

