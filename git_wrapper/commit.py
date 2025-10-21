#! /usr/bin/env python
"""This module acts as an interface for acting on git commits"""

import git
from future.utils import raise_from

from git_wrapper import exceptions
from git_wrapper.utils.decorators import reference_exists


class GitCommit(object):

    def __init__(self, git_repo, logger):
        """Constructor for GitCommit object

            :param repo.GitRepo git_repo: An already constructed GitRepo object to use
            :param logging.Logger logger: A pre-configured Python Logger object
        """
        self.git_repo = git_repo
        self.logger = logger

    def describe(self, sha):
        """Return tag and commit info for a given sha

           :param str sha: The SHA1 of the commit to describe
           :return dict: A dict with tag and patch data
        """
        try:
            # Get the describe output from git
            describe_output = self.git_repo.git.describe(sha, tags=True, always=True)
            
            # Try to get more detailed info
            try:
                # Get tag info if available
                tag_describe = self.git_repo.git.describe(sha, tags=True, exact_match=True)
                tag = tag_describe
                patches = 0
            except git.exc.GitCommandError:
                # No exact tag match, parse the describe output
                parts = describe_output.split('-')
                if len(parts) >= 3:
                    tag = '-'.join(parts[:-2])
                    patches = int(parts[-2])
                else:
                    tag = None
                    patches = 0
            
            return {
                'tag': tag,
                'patches': patches,
                'describe': describe_output
            }
        except git.exc.GitCommandError as e:
            self.logger.error("Failed to describe commit %s: %s", sha, str(e))
            raise_from(exceptions.GitCommandException("Failed to describe commit"), e)

    def commit(self, message, signoff=False):
        """Create a commit for changes to tracked files in the repo.
           Equivalent to `git commit -a -m <message>`.

           :param str message: The commit message
           :param bool signoff: Whether to add signed-off-by to commit message
        """
        if not message or not isinstance(message, str):
            self.logger.debug("Cannot create commit without commit message.")
            raise exceptions.CommitMessageMissingException('No commit message text provided.')

        try:
            # Add tracked files to the index
            self.git_repo.git.add(update=True)
            
            # Check if there are any changes to commit
            changes = self.git_repo.git.diff(name_only=True, staged=True)
            if not changes:
                self.logger.info("No changes to commit.")
                return False

            # Commit the changes
            self.logger.debug("Preparing to commit changes to the following files: %s", changes)
            if signoff:
                commit = self.git_repo.git.commit(message=message, all=True, signoff=True)
            else:
                commit = self.git_repo.git.commit(message=message, all=True)
            self.logger.info("Committed changes as commit %s", commit)
            return True
        except git.exc.GitCommandError as e:
            self.logger.error("Failed to commit changes: %s", str(e))
            raise_from(exceptions.GitCommandException("Failed to commit changes"), e)

    @reference_exists('hash_')
    def revert(self, hash_, message=None):
        """Revert a specified commit.

            :param str hash_: The commit hash or reference to rebase to
            :param str message: Extra info to be included in commit message
        """
        try:
            if message:
                # Revert with custom message
                self.git_repo.git.revert(hash_, no_edit=False, message=message)
            else:
                # Revert with default message
                self.git_repo.git.revert(hash_, no_edit=True)
            
            self.logger.info("Successfully reverted commit %s", hash_)
        except git.exc.GitCommandError as e:
            self.logger.error("Failed to revert commit %s: %s", hash_, str(e))
            raise_from(exceptions.GitCommandException("Failed to revert commit"), e)
