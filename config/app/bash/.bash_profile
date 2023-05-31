#!/bin/bash
# ~/.bash_profile

# PROFILE
# --------------------
# Sources ~/.profile to get its settings,
# because it isn't invoked if this files exists
if [ -r ~/.profile ]
then 
  source ~/.profile
fi

# BASHRC
# --------------------
# Sources ~/.bashrc in the interactive login case,
# because it isn't sourced for interactive login shells
case $- in
  *i*)
    if [ -r ~/.bashrc ]
    then
      source ~/.bashrc
    fi;;
    *) return;;
esac
